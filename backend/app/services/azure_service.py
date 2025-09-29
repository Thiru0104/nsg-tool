import os
import json
import csv
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
from azure.identity import DefaultAzureCredential, ClientSecretCredential
from azure.mgmt.network import NetworkManagementClient
from azure.mgmt.resource import ResourceManagementClient
from azure.mgmt.subscription import SubscriptionClient
from azure.mgmt.storage import StorageManagementClient
from azure.storage.blob import BlobServiceClient, BlobClient, ContainerClient
from azure.core.exceptions import AzureError
import logging
from ..core.config import settings

logger = logging.getLogger(__name__)

class AzureService:
    def __init__(self):
        self.subscription_id = settings.AZURE_SUBSCRIPTION_ID
        self.storage_connection_string = settings.AZURE_STORAGE_CONNECTION_STRING
        self.storage_account_name = getattr(settings, 'AZURE_STORAGE_ACCOUNT_NAME', None)
        self.storage_account_key = getattr(settings, 'AZURE_STORAGE_ACCOUNT_KEY', None)
        
        # Initialize credential first
        self.credential = self._get_credential()
        
        # Initialize subscription client (doesn't need subscription_id)
        self.subscription_client = SubscriptionClient(self.credential)
        
        # Initialize clients only if subscription_id is available
        if self.subscription_id:
            self.network_client = NetworkManagementClient(self.credential, self.subscription_id)
            self.resource_client = ResourceManagementClient(self.credential, self.subscription_id)
            self.storage_client = StorageManagementClient(self.credential, self.subscription_id)
            self.blob_service_client = self._get_blob_service_client()
        else:
            logger.warning("Azure subscription ID not found. Some Azure services will not be available.")
            self.network_client = None
            self.resource_client = None
            self.storage_client = None
            self.blob_service_client = None
    
    def _get_credential(self):
        """Get Azure credential based on environment"""
        try:
            # Try service principal first
            tenant_id = settings.AZURE_TENANT_ID
            client_id = settings.AZURE_CLIENT_ID
            client_secret = settings.AZURE_CLIENT_SECRET
            
            if all([tenant_id, client_id, client_secret]):
                return ClientSecretCredential(
                    tenant_id=tenant_id,
                    client_id=client_id,
                    client_secret=client_secret
                )
            else:
                # Fall back to default credential
                return DefaultAzureCredential()
        except Exception as e:
            logger.error(f"Failed to get Azure credential: {e}")
            raise
    
    def _get_blob_service_client(self):
        """Get blob service client"""
        try:
            if self.storage_connection_string:
                return BlobServiceClient.from_connection_string(self.storage_connection_string)
            elif self.storage_account_name and self.storage_account_key:
                account_url = f"https://{self.storage_account_name}.blob.core.windows.net"
                return BlobServiceClient(account_url=account_url, credential=self.storage_account_key)
            else:
                logger.warning("No storage credentials provided, blob operations will be disabled")
                return None
        except Exception as e:
            logger.error(f"Failed to get blob service client: {e}")
            return None
    
    # Subscription Management Methods
    async def list_subscriptions(self) -> List[Dict]:
        """List all available subscriptions"""
        try:
            subscriptions = []
            for subscription in self.subscription_client.subscriptions.list():
                subscriptions.append({
                    "id": subscription.subscription_id,
                    "display_name": subscription.display_name,
                    "state": subscription.state.value if subscription.state else "Unknown",
                    "tenant_id": subscription.tenant_id
                })
            return subscriptions
        except Exception as e:
            logger.error(f"Failed to list subscriptions: {e}")
            raise
    
    async def list_resource_groups(self, subscription_id: Optional[str] = None) -> List[Dict]:
        """List all resource groups in a subscription"""
        try:
            target_subscription_id = subscription_id or self.subscription_id
            if not target_subscription_id:
                raise ValueError("No subscription ID provided and no default subscription configured")
            
            resource_client = ResourceManagementClient(self.credential, target_subscription_id)
            resource_groups = []
            
            for rg in resource_client.resource_groups.list():
                resource_groups.append({
                    "name": rg.name,
                    "location": rg.location,
                    "id": rg.id,
                    "subscription_id": target_subscription_id,
                    "provisioning_state": rg.properties.provisioning_state if rg.properties else "Unknown",
                    "tags": rg.tags or {}
                })
            
            return resource_groups
        except Exception as e:
            logger.error(f"Failed to list resource groups: {e}")
            raise
    
    async def list_locations(self, subscription_id: Optional[str] = None) -> List[Dict]:
        """List all available Azure locations/regions for a subscription"""
        try:
            target_subscription_id = subscription_id or self.subscription_id
            if not target_subscription_id:
                raise ValueError("No subscription ID provided and no default subscription configured")
            
            # Use subscription client to get locations
            locations = []
            for location in self.subscription_client.subscriptions.list_locations(target_subscription_id):
                locations.append({
                    "name": location.name,
                    "display_name": location.display_name,
                    "latitude": location.latitude,
                    "longitude": location.longitude,
                    "subscription_id": target_subscription_id
                })
            
            return locations
        except Exception as e:
            logger.error(f"Failed to list locations: {e}")
            raise
    
    # NSG Management Methods
    async def list_nsgs(self, resource_group: Optional[str] = None, subscription_id: Optional[str] = None) -> List[Dict]:
        """List all NSGs in subscription or specific resource group"""
        try:
            # Use provided subscription_id or fall back to default
            target_subscription_id = subscription_id or self.subscription_id
            if not target_subscription_id:
                raise ValueError("No subscription ID provided and no default subscription configured")
            
            # Create network client for the target subscription
            network_client = NetworkManagementClient(self.credential, target_subscription_id)
            
            nsgs = []
            if resource_group:
                nsg_list = network_client.network_security_groups.list(resource_group)
            else:
                nsg_list = network_client.network_security_groups.list_all()
            
            for nsg in nsg_list:
                nsg_data = {
                    "id": nsg.id,
                    "name": nsg.name,
                    "location": nsg.location,
                    "resource_group": nsg.id.split('/')[4],
                    "subscription_id": target_subscription_id,
                    "provisioning_state": nsg.provisioning_state,
                    "etag": nsg.etag,
                    "tags": nsg.tags or {},
                    "inbound_rules": [],
                    "outbound_rules": [],
                    "network_interfaces": [],
                    "subnets": []
                }
                
                # Extract security rules - filter by direction
                if nsg.security_rules:
                    # Separate inbound and outbound rules based on direction
                    inbound_rules = [rule for rule in nsg.security_rules if rule.direction == 'Inbound']
                    outbound_rules = [rule for rule in nsg.security_rules if rule.direction == 'Outbound']
                    
                    nsg_data["inbound_rules"] = [
                        {
                            "id": rule.id,
                            "name": rule.name,
                            "priority": rule.priority,
                            "direction": rule.direction,
                            "access": rule.access,
                            "protocol": rule.protocol,
                            "source_port_range": rule.source_port_range,
                            "destination_port_range": rule.destination_port_range,
                            "source_address_prefix": rule.source_address_prefix,
                            "destination_address_prefix": rule.destination_address_prefix,
                            "provisioning_state": rule.provisioning_state
                        }
                        for rule in inbound_rules
                    ]
                    
                    nsg_data["outbound_rules"] = [
                        {
                            "id": rule.id,
                            "name": rule.name,
                            "priority": rule.priority,
                            "direction": rule.direction,
                            "access": rule.access,
                            "protocol": rule.protocol,
                            "source_port_range": rule.source_port_range,
                            "destination_port_range": rule.destination_port_range,
                            "source_address_prefix": rule.source_address_prefix,
                            "destination_address_prefix": rule.destination_address_prefix,
                            "provisioning_state": rule.provisioning_state
                        }
                        for rule in outbound_rules
                    ]
                
                nsgs.append(nsg_data)
            
            return nsgs
        except AzureError as e:
            logger.error(f"Failed to list NSGs: {e}")
            raise
    
    async def get_nsg(self, resource_group: str, nsg_name: str) -> Optional[Dict]:
        """Get specific NSG details"""
        try:
            nsg = self.network_client.network_security_groups.get(resource_group, nsg_name)
            return {
                "id": nsg.id,
                "name": nsg.name,
                "location": nsg.location,
                "resource_group": resource_group,
                "subscription_id": self.subscription_id,
                "provisioning_state": nsg.provisioning_state,
                "etag": nsg.etag,
                "tags": nsg.tags or {},
                "inbound_rules": [
                    {
                        "id": rule.id,
                        "name": rule.name,
                        "priority": rule.priority,
                        "direction": rule.direction,
                        "access": rule.access,
                        "protocol": rule.protocol,
                        "source_port_range": rule.source_port_range,
                        "destination_port_range": rule.destination_port_range,
                        "source_address_prefix": rule.source_address_prefix,
                        "destination_address_prefix": rule.destination_address_prefix,
                        "provisioning_state": rule.provisioning_state
                    }
                    for rule in (nsg.security_rules or []) if rule.direction == 'Inbound'
                ],
                "outbound_rules": [
                    {
                        "id": rule.id,
                        "name": rule.name,
                        "priority": rule.priority,
                        "direction": rule.direction,
                        "access": rule.access,
                        "protocol": rule.protocol,
                        "source_port_range": rule.source_port_range,
                        "destination_port_range": rule.destination_port_range,
                        "source_address_prefix": rule.source_address_prefix,
                        "destination_address_prefix": rule.destination_address_prefix,
                        "provisioning_state": rule.provisioning_state
                    }
                    for rule in (nsg.security_rules or []) if rule.direction == 'Outbound'
                ]
            }
        except AzureError as e:
            logger.error(f"Failed to get NSG {nsg_name}: {e}")
            return None
    
    async def update_nsg_rules(self, resource_group: str, nsg_name: str, 
                             inbound_rules: List[Dict], outbound_rules: List[Dict]) -> bool:
        """Update NSG security rules"""
        try:
            # Get current NSG
            nsg = self.network_client.network_security_groups.get(resource_group, nsg_name)
            
            # Update security rules
            from azure.mgmt.network.models import SecurityRule
            
            # Convert inbound rules
            security_rules = []
            for rule_data in inbound_rules:
                rule = SecurityRule(
                    name=rule_data["name"],
                    priority=rule_data["priority"],
                    direction=rule_data["direction"],
                    access=rule_data["access"],
                    protocol=rule_data["protocol"],
                    source_port_range=rule_data.get("source_port_range"),
                    destination_port_range=rule_data.get("destination_port_range"),
                    source_address_prefix=rule_data.get("source_address_prefix"),
                    destination_address_prefix=rule_data.get("destination_address_prefix")
                )
                security_rules.append(rule)
            
            # Update NSG
            nsg.security_rules = security_rules
            
            # Apply changes
            poller = self.network_client.network_security_groups.begin_create_or_update(
                resource_group, nsg_name, nsg
            )
            poller.result()  # Wait for completion
            
            logger.info(f"Successfully updated NSG {nsg_name}")
            return True
        except AzureError as e:
            logger.error(f"Failed to update NSG {nsg_name}: {e}")
            return False
    
    # Backup and Restore Methods
    async def create_backup(self, nsg_data: Dict, backup_name: str, 
                          container_name: str = "nsg-backups") -> Optional[str]:
        """Create backup of NSG configuration to blob storage"""
        if not self.blob_service_client:
            logger.error("Blob service client not available")
            return None
        
        try:
            # Create container if it doesn't exist
            container_client = self.blob_service_client.get_container_client(container_name)
            try:
                container_client.get_container_properties()
            except:
                container_client.create_container()
            
            # Create backup data
            backup_data = {
                "nsg_id": nsg_data["id"],
                "nsg_name": nsg_data["name"],
                "resource_group": nsg_data["resource_group"],
                "subscription_id": nsg_data["subscription_id"],
                "backup_timestamp": datetime.utcnow().isoformat(),
                "backup_name": backup_name,
                "configuration": nsg_data,
                "metadata": {
                    "created_by": "Neturra",
                    "version": "1.0",
                    "backup_type": "manual"
                }
            }
            
            # Upload to blob storage
            blob_name = f"{nsg_data['name']}/{backup_name}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
            blob_client = container_client.get_blob_client(blob_name)
            
            blob_client.upload_blob(
                json.dumps(backup_data, indent=2),
                overwrite=True
            )
            
            blob_url = blob_client.url
            logger.info(f"Backup created successfully: {blob_url}")
            return blob_url
        except Exception as e:
            logger.error(f"Failed to create backup: {e}")
            return None
    
    async def restore_backup(self, blob_url: str, resource_group: str, 
                           nsg_name: str) -> bool:
        """Restore NSG configuration from backup"""
        try:
            # Download backup data
            blob_client = BlobClient.from_blob_url(blob_url)
            backup_content = blob_client.download_blob().readall()
            backup_data = json.loads(backup_content)
            
            # Extract configuration
            nsg_config = backup_data["configuration"]
            
            # Restore NSG rules
            inbound_rules = nsg_config.get("inbound_rules", [])
            outbound_rules = nsg_config.get("outbound_rules", [])
            
            success = await self.update_nsg_rules(
                resource_group, nsg_name, inbound_rules, outbound_rules
            )
            
            if success:
                logger.info(f"Successfully restored NSG {nsg_name} from backup")
                return True
            else:
                logger.error(f"Failed to restore NSG {nsg_name}")
                return False
        except Exception as e:
            logger.error(f"Failed to restore backup: {e}")
            return False
    
    async def export_to_csv(self, nsg_data: Dict, filename: str,
                          container_name: str = "nsg-exports") -> Optional[str]:
        """Export NSG configuration to CSV format"""
        if not self.blob_service_client:
            logger.error("Blob service client not available")
            return None
        
        try:
            # Create container if it doesn't exist
            container_client = self.blob_service_client.get_container_client(container_name)
            try:
                container_client.get_container_properties()
            except:
                container_client.create_container()
            
            # Prepare enhanced CSV data matching the detailed format
            import io
            output = io.StringIO()
            writer = csv.writer(output)
            
            # Write header matching the detailed format
            writer.writerow([
                'Subscription', 'Resource Group', 'NSG Name', 'Rule Name', 'Direction', 
                'Priority', 'Access', 'Protocol', 'Source', 'Destination', 
                'Owner Address', 'Destination Address', 'Source Alias', 'Destination Alias', 'Description'
            ])
            
            subscription_name = nsg_data.get('subscription_id', '')[:8] if nsg_data.get('subscription_id') else 'Prod'
            resource_group = nsg_data.get('resource_group', '') or 'rg-nsg'
            nsg_name = nsg_data.get('name', '') or 'nsg_name'
            
            # Add inbound rules
            for rule in nsg_data.get("inbound_rules", []):
                source_port = rule.get('source_port_range', '*')
                dest_port = rule.get('destination_port_range', '*')
                source_addr = rule.get('source_address_prefix', '*')
                dest_addr = rule.get('destination_address_prefix', '*')
                
                # Format source and destination with ports if specified
                source = f"{source_addr}:{source_port}" if source_port != '*' else source_addr
                destination = f"{dest_addr}:{dest_port}" if dest_port != '*' else dest_addr
                
                writer.writerow([
                    subscription_name,
                    resource_group,
                    nsg_name,
                    rule.get('name', ''),
                    'Inbound',
                    rule.get('priority', ''),
                    rule.get('access', ''),
                    rule.get('protocol', '*'),
                    source,
                    destination,
                    source_addr,  # Owner Address
                    dest_addr,    # Destination Address
                    'None',       # Source Alias
                    'None',       # Destination Alias
                    rule.get('description', f"Allow {rule.get('access', '').lower()} inbound traffic")
                ])
            
            # Add outbound rules
            for rule in nsg_data.get("outbound_rules", []):
                source_port = rule.get('source_port_range', '*')
                dest_port = rule.get('destination_port_range', '*')
                source_addr = rule.get('source_address_prefix', '*')
                dest_addr = rule.get('destination_address_prefix', '*')
                
                # Format source and destination with ports if specified
                source = f"{source_addr}:{source_port}" if source_port != '*' else source_addr
                destination = f"{dest_addr}:{dest_port}" if dest_port != '*' else dest_addr
                
                writer.writerow([
                    subscription_name,
                    resource_group,
                    nsg_name,
                    rule.get('name', ''),
                    'Outbound',
                    rule.get('priority', ''),
                    rule.get('access', ''),
                    rule.get('protocol', '*'),
                    source,
                    destination,
                    source_addr,  # Owner Address
                    dest_addr,    # Destination Address
                    'None',       # Source Alias
                    'None',       # Destination Alias
                    rule.get('description', f"Allow {rule.get('access', '').lower()} outbound traffic")
                ])
            csv_content = output.getvalue()
            
            # Upload to blob storage
            blob_name = f"{nsg_data['name']}/{filename}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
            blob_client = container_client.get_blob_client(blob_name)
            
            blob_client.upload_blob(csv_content, overwrite=True)
            
            blob_url = blob_client.url
            logger.info(f"CSV export created successfully: {blob_url}")
            return blob_url
        except Exception as e:
            logger.error(f"Failed to export to CSV: {e}")
            return None
    
    async def upload_blob(self, content: str, filename: str, container_name: str = "nsg-backups", content_type: str = "text/plain") -> Optional[str]:
        """Upload content to blob storage (async version)"""
        if not self.blob_service_client:
            logger.error("Blob service client not available")
            return None
        
        try:
            # Create container if it doesn't exist
            container_client = self.blob_service_client.get_container_client(container_name)
            try:
                container_client.get_container_properties()
            except:
                container_client.create_container()
            
            # Upload to blob storage
            blob_client = container_client.get_blob_client(filename)
            try:
                from azure.storage.blob import ContentSettings
                content_settings = ContentSettings(content_type=content_type)
                blob_client.upload_blob(content, overwrite=True, content_settings=content_settings)
            except Exception as cs_error:
                # Fallback without content settings if there's an issue
                logger.warning(f"ContentSettings error: {cs_error}, uploading without content settings")
                blob_client.upload_blob(content, overwrite=True)
            
            blob_url = blob_client.url
            logger.info(f"File uploaded successfully: {blob_url}")
            return blob_url
        except Exception as e:
            logger.error(f"Failed to upload blob: {e}")
            return None
    
    def upload_blob_sync(self, content: str, filename: str, container_name: str = "nsg-backups", content_type: str = "text/plain") -> Optional[str]:
        """Upload content to blob storage (synchronous version)"""
        if not self.blob_service_client:
            logger.error("Blob service client not available")
            return None
        
        try:
            # Create container if it doesn't exist
            container_client = self.blob_service_client.get_container_client(container_name)
            try:
                container_client.get_container_properties()
            except:
                container_client.create_container()
            
            # Upload to blob storage
            blob_client = container_client.get_blob_client(filename)
            try:
                from azure.storage.blob import ContentSettings
                content_settings = ContentSettings(content_type=content_type)
                blob_client.upload_blob(content, overwrite=True, content_settings=content_settings)
            except Exception as cs_error:
                # Fallback without content settings if there's an issue
                logger.warning(f"ContentSettings error: {cs_error}, uploading without content settings")
                blob_client.upload_blob(content, overwrite=True)
            
            blob_url = blob_client.url
            logger.info(f"File uploaded successfully: {blob_url}")
            return blob_url
        except Exception as e:
            logger.error(f"Failed to upload blob: {e}")
            return None
    
    # Compliance and Analysis Methods
    async def analyze_compliance(self, nsg_data: Dict, golden_rules: Dict) -> Dict:
        """Analyze NSG compliance against golden rules"""
        try:
            analysis = {
                "compliance_score": 0,
                "missing_rules": [],
                "extra_rules": [],
                "recommendations": [],
                "risk_level": "low"
            }
            
            current_inbound = {rule["name"]: rule for rule in nsg_data.get("inbound_rules", [])}
            current_outbound = {rule["name"]: rule for rule in nsg_data.get("outbound_rules", [])}
            
            golden_inbound = {rule["name"]: rule for rule in golden_rules.get("inbound_rules", [])}
            golden_outbound = {rule["name"]: rule for rule in golden_rules.get("outbound_rules", [])}
            
            # Find missing rules
            for rule_name, rule_data in golden_inbound.items():
                if rule_name not in current_inbound:
                    analysis["missing_rules"].append(rule_name)
            
            for rule_name, rule_data in golden_outbound.items():
                if rule_name not in current_outbound:
                    analysis["missing_rules"].append(rule_name)
            
            # Find extra rules
            for rule_name in current_inbound:
                if rule_name not in golden_inbound:
                    analysis["extra_rules"].append(rule_name)
            
            for rule_name in current_outbound:
                if rule_name not in golden_outbound:
                    analysis["extra_rules"].append(rule_name)
            
            # Calculate compliance score
            total_golden_rules = len(golden_inbound) + len(golden_outbound)
            missing_count = len(analysis["missing_rules"])
            extra_count = len(analysis["extra_rules"])
            
            if total_golden_rules > 0:
                base_score = 100 - (missing_count / total_golden_rules * 100)
                # Penalize extra rules
                penalty = min(extra_count * 5, 20)  # Max 20% penalty for extra rules
                analysis["compliance_score"] = max(0, base_score - penalty)
            else:
                analysis["compliance_score"] = 100
            
            # Determine risk level
            if analysis["compliance_score"] >= 90:
                analysis["risk_level"] = "low"
            elif analysis["compliance_score"] >= 70:
                analysis["risk_level"] = "medium"
            elif analysis["compliance_score"] >= 50:
                analysis["risk_level"] = "high"
            else:
                analysis["risk_level"] = "critical"
            
            # Generate recommendations
            if analysis["missing_rules"]:
                analysis["recommendations"].append(
                    f"Add missing rules: {', '.join(analysis['missing_rules'])}"
                )
            
            if analysis["extra_rules"]:
                analysis["recommendations"].append(
                    f"Review and potentially remove extra rules: {', '.join(analysis['extra_rules'])}"
                )
            
            return analysis
        except Exception as e:
            logger.error(f"Failed to analyze compliance: {e}")
            return {
                "compliance_score": 0,
                "missing_rules": [],
                "extra_rules": [],
                "recommendations": ["Failed to analyze compliance"],
                "risk_level": "unknown"
            }
    
    # State Management Methods
    async def create_state_snapshot(self, nsg_data: Dict, change_type: str, 
                                  changed_by: str, change_reason: str = None) -> Dict:
        """Create a state snapshot for rollback purposes"""
        try:
            snapshot = {
                "nsg_id": nsg_data["id"],
                "nsg_name": nsg_data["name"],
                "resource_group": nsg_data["resource_group"],
                "change_type": change_type,
                "changed_by": changed_by,
                "change_reason": change_reason,
                "timestamp": datetime.utcnow().isoformat(),
                "configuration": nsg_data,
                "etag": nsg_data.get("etag")
            }
            
            # Store snapshot in blob storage
            if self.blob_service_client:
                container_name = "nsg-snapshots"
                container_client = self.blob_service_client.get_container_client(container_name)
                try:
                    container_client.get_container_properties()
                except:
                    container_client.create_container()
                
                blob_name = f"{nsg_data['name']}/snapshot_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
                blob_client = container_client.get_blob_client(blob_name)
                
                blob_client.upload_blob(
                    json.dumps(snapshot, indent=2),
                    overwrite=True
                )
                
                snapshot["blob_url"] = blob_client.url
            
            return snapshot
        except Exception as e:
            logger.error(f"Failed to create state snapshot: {e}")
            return {}
    
    async def rollback_to_snapshot(self, snapshot: Dict) -> bool:
        """Rollback NSG to a previous state snapshot"""
        try:
            if "blob_url" not in snapshot:
                logger.error("No blob URL in snapshot")
                return False
            
            # Download snapshot data
            blob_client = BlobClient.from_blob_url(snapshot["blob_url"])
            snapshot_content = blob_client.download_blob().readall()
            snapshot_data = json.loads(snapshot_content)
            
            # Restore configuration
            nsg_config = snapshot_data["configuration"]
            resource_group = nsg_config["resource_group"]
            nsg_name = nsg_config["name"]
            
            inbound_rules = nsg_config.get("inbound_rules", [])
            outbound_rules = nsg_config.get("outbound_rules", [])
            
            success = await self.update_nsg_rules(
                resource_group, nsg_name, inbound_rules, outbound_rules
            )
            
            if success:
                logger.info(f"Successfully rolled back NSG {nsg_name} to snapshot")
                return True
            else:
                logger.error(f"Failed to rollback NSG {nsg_name}")
                return False
        except Exception as e:
            logger.error(f"Failed to rollback to snapshot: {e}")
            return False
    
    async def list_containers(self) -> List[Dict]:
        """List all containers in the storage account"""
        if not self.blob_service_client:
            logger.error("Blob service client not available")
            return []
        
        try:
            containers = []
            for container in self.blob_service_client.list_containers():
                containers.append({
                    "name": container.name,
                    "last_modified": container.last_modified.isoformat() if container.last_modified else None,
                    "public_access": container.public_access.value if container.public_access else "None",
                    "metadata": container.metadata or {}
                })
            return containers
        except Exception as e:
            logger.error(f"Failed to list containers: {e}")
            return []
    
    async def list_storage_accounts(self, subscription_id: Optional[str] = None) -> List[Dict]:
        """List all storage accounts in the subscription"""
        try:
            target_subscription_id = subscription_id or self.subscription_id
            if not target_subscription_id:
                raise ValueError("No subscription ID provided and no default subscription configured")
            
            # Use the correct subscription if different from default
            storage_client = self.storage_client
            if subscription_id and subscription_id != self.subscription_id:
                storage_client = StorageManagementClient(self.credential, target_subscription_id)
            
            storage_accounts = []
            for account in storage_client.storage_accounts.list():
                # Get additional properties
                account_details = storage_client.storage_accounts.get_properties(
                    account.name.split('/')[-3],  # resource group name
                    account.name.split('/')[-1]   # storage account name
                )
                
                storage_accounts.append({
                    "id": account.id,
                    "name": account.name.split('/')[-1],
                    "resource_group": account.id.split('/')[4],
                    "location": account.location,
                    "sku": account.sku.name if account.sku else "Unknown",
                    "kind": account.kind.value if account.kind else "Unknown",
                    "subscription_id": target_subscription_id,
                    "provisioning_state": account_details.provisioning_state.value if account_details.provisioning_state else "Unknown",
                    "creation_time": account_details.creation_time.isoformat() if account_details.creation_time else None,
                    "primary_endpoints": {
                        "blob": account_details.primary_endpoints.blob if account_details.primary_endpoints else None,
                        "file": account_details.primary_endpoints.file if account_details.primary_endpoints else None,
                        "queue": account_details.primary_endpoints.queue if account_details.primary_endpoints else None,
                        "table": account_details.primary_endpoints.table if account_details.primary_endpoints else None
                    } if account_details.primary_endpoints else {}
                })
            
            return storage_accounts
        except Exception as e:
            logger.error(f"Failed to list storage accounts: {e}")
            return []
