# Neturra Azure Cloud Deployment Guide

This guide provides step-by-step instructions for deploying the Neturra platform to Azure cloud in production.

## 🏗️ Production Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Azure CDN     │    │  Azure Front    │    │  Azure API      │
│   (Static)      │◄──►│   Door (WAF)    │◄──►│  Management     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  Azure Blob     │    │  Azure App      │    │  Azure          │
│   Storage       │    │   Service       │    │  Container      │
│  (Frontend)     │    │  (Backend)      │    │  Instances      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │                       │
                                ▼                       ▼
                       ┌─────────────────┐    ┌─────────────────┐
                       │  Azure Redis    │    │  Azure          │
                       │    Cache        │    │  Database for   │
                       └─────────────────┘    │  PostgreSQL     │
                                              └─────────────────┘
```

## 📋 Prerequisites

1. **Azure Subscription** with billing enabled
2. **Azure CLI** installed and configured
3. **Docker** installed locally
4. **Git** for version control
5. **Azure Service Principal** with appropriate permissions

## 🚀 Step-by-Step Deployment

### 1. Azure Infrastructure Setup

#### 1.1 Create Resource Group
```bash
# Login to Azure
az login

# Create resource group
az group create \
  --name neturra-prod-rg \
  --location eastus \
  --tags Environment=Production Project=Neturra
```

#### 1.2 Create Azure Container Registry (ACR)
```bash
# Create ACR
az acr create \
  --resource-group neturra-prod-rg \
  --name neturraacr \
  --sku Standard \
  --admin-enabled true

# Get ACR credentials
az acr credential show --name neturraacr
```

#### 1.3 Create Azure Database for PostgreSQL
```bash
# Create PostgreSQL server
az postgres flexible-server create \
  --resource-group neturra-prod-rg \
  --name neturra-postgres \
  --admin-user neturra \
  --admin-password "YourStrongPassword123!" \
  --sku-name Standard_B1ms \
  --version 15 \
  --storage-size 32 \
  --location eastus

# Create database
az postgres flexible-server db create \
  --resource-group neturra-prod-rg \
  --server-name neturra-postgres \
  --database-name neturra

# Get connection string
az postgres flexible-server show-connection-string \
  --server-name neturra-postgres \
  --admin-user neturra \
  --admin-password "YourStrongPassword123!" \
  --database-name neturra
```

#### 1.4 Create Azure Redis Cache
```bash
# Create Redis Cache
az redis create \
  --resource-group neturra-prod-rg \
  --name neturra-redis \
  --location eastus \
  --sku Standard \
  --vm-size C1 \
  --enable-non-ssl-port false

# Get Redis connection string
az redis list-keys \
  --resource-group neturra-prod-rg \
  --name neturra-redis
```

#### 1.5 Create Azure Key Vault
```bash
# Create Key Vault
az keyvault create \
  --resource-group neturra-prod-rg \
  --name neturra-kv \
  --location eastus \
  --sku standard

# Store secrets
az keyvault secret set \
  --vault-name neturra-kv \
  --name "DATABASE-URL" \
  --value "postgresql+asyncpg://neturra:YourStrongPassword123!@neturra-postgres.postgres.database.azure.com:5432/neturra"

az keyvault secret set \
  --vault-name neturra-kv \
  --name "REDIS-URL" \
  --value "rediss://:YourRedisKey@neturra-redis.redis.cache.windows.net:6380/0"

az keyvault secret set \
  --vault-name neturra-kv \
  --name "SECRET-KEY" \
  --value "your-production-secret-key-here"

az keyvault secret set \
  --vault-name neturra-kv \
  --name "SESSION-SECRET" \
  --value "your-production-session-secret-here"

az keyvault secret set \
  --vault-name neturra-kv \
  --name "JWT-SECRET" \
  --value "your-production-jwt-secret-here"
```

#### 1.6 Create Azure Storage Account
```bash
# Create storage account
az storage account create \
  --resource-group neturra-prod-rg \
  --name neturrastorage \
  --location eastus \
  --sku Standard_LRS \
  --kind StorageV2

# Create blob container
az storage container create \
  --account-name neturrastorage \
  --name neturra-reports

# Get storage connection string
az storage account show-connection-string \
  --resource-group neturra-prod-rg \
  --name neturrastorage
```

### 2. Backend Deployment

#### 2.1 Build and Push Backend Image
```bash
# Login to ACR
az acr login --name neturraacr

# Build backend image
docker build -t neturraacr.azurecr.io/neturra-backend:latest ./backend

# Push to ACR
docker push neturraacr.azurecr.io/neturra-backend:latest
```

#### 2.2 Create Azure Container Instances (Backend)
```bash
# Create backend container instance
az container create \
  --resource-group neturra-prod-rg \
  --name neturra-backend \
  --image neturraacr.azurecr.io/neturra-backend:latest \
  --registry-login-server neturraacr.azurecr.io \
  --registry-username neturraacr \
  --registry-password "YourACRPassword" \
  --dns-name-label neturra-backend \
  --ports 8007 \
  --environment-variables \
    DATABASE_URL="postgresql+asyncpg://neturra:YourStrongPassword123!@neturra-postgres.postgres.database.azure.com:5432/neturra" \
    REDIS_URL="rediss://:YourRedisKey@neturra-redis.redis.cache.windows.net:6380/0" \
    AZURE_TENANT_ID="your-tenant-id" \
    AZURE_CLIENT_ID="your-client-id" \
    AZURE_CLIENT_SECRET="your-client-secret" \
    AZURE_SUBSCRIPTION_ID="your-subscription-id" \
    AZURE_KEY_VAULT_URL="https://neturra-kv.vault.azure.net/" \
    SECRET_KEY="your-production-secret-key" \
    SESSION_SECRET="your-production-session-secret" \
    JWT_SECRET="your-production-jwt-secret" \
    ENVIRONMENT="production" \
    DEBUG="false"
```

### 3. Frontend Deployment

#### 3.1 Build Frontend for Production
```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install --legacy-peer-deps

# Set production environment variables
set REACT_APP_API_URL=https://neturra-backend.eastus.azurecontainer.io
set REACT_APP_WS_URL=wss://neturra-backend.eastus.azurecontainer.io/ws

# Build for production
npm run build
```

#### 3.2 Deploy to Azure Blob Storage
```bash
# Install Azure Storage CLI extension
az extension add --name storage-preview

# Upload frontend build to blob storage
az storage blob upload-batch \
  --account-name neturrastorage \
  --auth-mode key \
  --source ./build \
  --destination '$web' \
  --destination-path '/'
```

#### 3.3 Configure Static Website
```bash
# Enable static website hosting
az storage blob service-properties update \
  --account-name neturrastorage \
  --static-website \
  --index-document index.html \
  --404-document index.html
```

### 4. Azure Front Door Setup

#### 4.1 Create Front Door Profile
```bash
# Create Front Door profile
az network front-door create \
  --resource-group neturra-prod-rg \
  --name neturra-frontdoor \
  --backend-address neturra-backend.eastus.azurecontainer.io \
  --backend-address neturrastorage.z13.web.core.windows.net
```

#### 4.2 Configure Custom Domain
```bash
# Add custom domain
az network front-door frontend-endpoint create \
  --resource-group neturra-prod-rg \
  --profile-name neturra-frontdoor \
  --name neturra-frontend \
  --host-name your-domain.com

# Configure SSL certificate
az network front-door frontend-endpoint enable-https \
  --resource-group neturra-prod-rg \
  --profile-name neturra-frontdoor \
  --name neturra-frontend \
  --certificate-source AzureKeyVault \
  --vault-id "/subscriptions/your-subscription-id/resourceGroups/neturra-prod-rg/providers/Microsoft.KeyVault/vaults/neturra-kv" \
  --certificate-name "your-ssl-certificate"
```

### 5. Monitoring and Logging

#### 5.1 Create Application Insights
```bash
# Create Application Insights
az monitor app-insights component create \
  --resource-group neturra-prod-rg \
  --app neturra-insights \
  --location eastus \
  --kind web
```

#### 5.2 Configure Log Analytics
```bash
# Create Log Analytics workspace
az monitor log-analytics workspace create \
  --resource-group neturra-prod-rg \
  --workspace-name neturra-logs \
  --location eastus
```

### 6. Security Configuration

#### 6.1 Configure Network Security Groups
```bash
# Create NSG for backend
az network nsg create \
  --resource-group neturra-prod-rg \
  --name neturra-backend-nsg \
  --location eastus

# Add security rules
az network nsg rule create \
  --resource-group neturra-prod-rg \
  --nsg-name neturra-backend-nsg \
  --name allow-https \
  --protocol tcp \
  --priority 100 \
  --destination-port-range 443 \
  --access allow
```

#### 6.2 Configure Azure Key Vault Access Policies
```bash
# Grant access to backend service principal
az keyvault set-policy \
  --name neturra-kv \
  --spn "your-backend-service-principal-id" \
  --secret-permissions get list
```

### 7. CI/CD Pipeline Setup

#### 7.1 Create Azure DevOps Pipeline
Create `.azure-pipelines/azure-pipelines.yml`:

```yaml
trigger:
  - main

variables:
  dockerRegistryServiceConnection: 'neturra-acr-connection'
  imageRepository: 'neturra-backend'
  containerRegistry: 'neturraacr.azurecr.io'
  dockerfilePath: '**/Dockerfile'
  tag: '$(Build.BuildId)'

stages:
- stage: Build
  displayName: Build and Push
  jobs:
  - job: Build
    displayName: Build Backend
    pool:
      vmImage: 'ubuntu-latest'
    steps:
    - task: Docker@2
      displayName: Build and Push Backend Image
      inputs:
        command: 'buildAndPush'
        repository: '$(imageRepository)'
        dockerfile: '$(dockerfilePath)'
        containerRegistry: '$(dockerRegistryServiceConnection)'
        tags: |
          $(tag)
          latest

- stage: Deploy
  displayName: Deploy to Production
  dependsOn: Build
  jobs:
  - deployment: Deploy
    displayName: Deploy Backend
    environment: 'production'
    strategy:
      runOnce:
        deploy:
          steps:
          - task: AzureCLI@2
            displayName: Deploy to Container Instances
            inputs:
              azureSubscription: 'neturra-subscription'
              scriptType: 'bash'
              scriptLocation: 'inlineScript'
              inlineScript: |
                az container create \
                  --resource-group neturra-prod-rg \
                  --name neturra-backend \
                  --image $(containerRegistry)/$(imageRepository):$(tag) \
                  --registry-login-server $(containerRegistry) \
                  --registry-username $(ACR_USERNAME) \
                  --registry-password $(ACR_PASSWORD) \
                  --dns-name-label neturra-backend \
                  --ports 8007
```

### 8. Environment Variables for Production

Create `.env.production`:

```env
# Azure Configuration
AZURE_TENANT_ID=your-tenant-id
AZURE_CLIENT_ID=your-client-id
AZURE_CLIENT_SECRET=your-client-secret
AZURE_SUBSCRIPTION_ID=your-subscription-id
AZURE_KEY_VAULT_URL=https://neturra-kv.vault.azure.net/

# Database Configuration
DATABASE_URL=postgresql+asyncpg://neturra:YourStrongPassword123!@neturra-postgres.postgres.database.azure.com:5432/neturra
REDIS_URL=rediss://:YourRedisKey@neturra-redis.redis.cache.windows.net:6380/0

# Application Configuration
SECRET_KEY=your-production-secret-key
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO

# Frontend Configuration
REACT_APP_API_URL=https://neturra-backend.eastus.azurecontainer.io
REACT_APP_WS_URL=wss://neturra-backend.eastus.azurecontainer.io/ws

# Azure Blob Storage
AZURE_STORAGE_CONNECTION_STRING=your-storage-connection-string
AZURE_STORAGE_CONTAINER_NAME=neturra-reports

# Security Configuration
CORS_ORIGINS=https://your-domain.com,https://www.your-domain.com
SESSION_SECRET=your-production-session-secret
JWT_SECRET=your-production-jwt-secret
JWT_ALGORITHM=HS256
JWT_EXPIRATION=3600
```

### 9. Monitoring and Maintenance

#### 9.1 Set up Alerts
```bash
# Create alert for backend availability
az monitor metrics alert create \
  --resource-group neturra-prod-rg \
  --name backend-availability-alert \
  --description "Alert when backend is down" \
  --scopes "/subscriptions/your-subscription-id/resourceGroups/neturra-prod-rg/providers/Microsoft.ContainerInstance/containerGroups/neturra-backend" \
  --condition "avg Percentage CPU > 80" \
  --window-size 5m \
  --evaluation-frequency 1m
```

#### 9.2 Backup Strategy
```bash
# Enable PostgreSQL backup
az postgres flexible-server update \
  --resource-group neturra-prod-rg \
  --name neturra-postgres \
  --backup-retention 30 \
  --geo-redundant-backup Enabled
```

## 🔧 Post-Deployment Verification

### 1. Health Checks
```bash
# Test backend API
curl https://neturra-backend.eastus.azurecontainer.io/health

# Test frontend
curl https://your-domain.com

# Test database connection
az postgres flexible-server execute \
  --resource-group neturra-prod-rg \
  --name neturra-postgres \
  --database-name neturra \
  --querytext "SELECT version();"
```

### 2. Performance Testing
```bash
# Test API performance
ab -n 1000 -c 10 https://neturra-backend.eastus.azurecontainer.io/api/v1/health

# Monitor metrics
az monitor metrics list \
  --resource "/subscriptions/your-subscription-id/resourceGroups/neturra-prod-rg/providers/Microsoft.ContainerInstance/containerGroups/neturra-backend" \
  --metric "CpuPercentage"
```

## 📊 Cost Optimization

### 1. Right-sizing Resources
- Use Azure Container Instances for development/testing
- Consider Azure Kubernetes Service (AKS) for production scaling
- Use Azure App Service for simpler deployments

### 2. Reserved Instances
```bash
# Purchase reserved instances for cost savings
az vm reservation create \
  --resource-group neturra-prod-rg \
  --reserved-resource-type VirtualMachines \
  --billing-scope /subscriptions/your-subscription-id \
  --term P1Y \
  --quantity 1
```

## 🔒 Security Best Practices

1. **Use Managed Identities** for Azure services
2. **Enable Azure Security Center** monitoring
3. **Implement Network Security Groups** (NSGs)
4. **Use Azure Key Vault** for all secrets
5. **Enable Azure DDoS Protection**
6. **Configure Azure Firewall** for additional protection

## 📚 Additional Resources

- [Azure Container Instances Documentation](https://docs.microsoft.com/en-us/azure/container-instances/)
- [Azure Database for PostgreSQL](https://docs.microsoft.com/en-us/azure/postgresql/)
- [Azure Redis Cache](https://docs.microsoft.com/en-us/azure/azure-cache-for-redis/)
- [Azure Front Door](https://docs.microsoft.com/en-us/azure/frontdoor/)
- [Azure Key Vault](https://docs.microsoft.com/en-us/azure/key-vault/)

## 🆘 Troubleshooting

### Common Issues

1. **Container Startup Failures**
   - Check container logs: `az container logs --name neturra-backend --resource-group neturra-prod-rg`
   - Verify environment variables
   - Check network connectivity

2. **Database Connection Issues**
   - Verify firewall rules
   - Check connection string format
   - Ensure SSL is properly configured

3. **Frontend Build Issues**
   - Clear npm cache: `npm cache clean --force`
   - Delete node_modules and reinstall
   - Check for TypeScript compilation errors

4. **Performance Issues**
   - Monitor Azure metrics
   - Check database query performance
   - Optimize container resource allocation
