import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { 
  Cloud, 
  Shield, 
  Database, 
  RotateCcw, 
  FileText, 
  Bot,
  Settings,
  Search,
  Bell,
  User,
  ChevronDown,
  BarChart3,
  Activity
} from 'lucide-react';
import { useProgress } from '../contexts/ProgressContext';
import ProgressSidebar from './ProgressSidebar';

interface LayoutProps {
  children: React.ReactNode;
}

const Layout: React.FC<LayoutProps> = ({ children }) => {
  const location = useLocation();
  const { isProgressSidebarOpen, toggleProgressSidebar, progressItems } = useProgress();
  
  const activeProgressItems = progressItems.filter(item => 
    item.status === 'in_progress' || item.status === 'pending'
  );

  const navigation = [
    { name: 'Dashboard', href: '/', icon: Cloud },
    { name: 'NSGs', href: '/nsgs', icon: Shield },
    { name: 'Backup', href: '/backup', icon: Database },
    { name: 'Restore', href: '/restore', icon: RotateCcw },
    { name: 'Golden Rule', href: '/golden-rule', icon: FileText },
    { name: 'Reports', href: '/reports', icon: BarChart3 },
    { name: 'NSG Validation', href: '/nsg-validation-enhanced', icon: Search },
    { name: 'AI Agents', href: '/agents', icon: Bot },
    { name: 'Settings', href: '/settings', icon: Settings },
  ];

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50">
      {/* Header */}
      <header className="bg-white/90 backdrop-blur-xl shadow-xl border-b border-slate-200/60 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-20">
            {/* Logo and Navigation */}
            <div className="flex items-center">
              <div className="flex items-center group">
                <div className="relative">
                  <div className="absolute inset-0 bg-gradient-to-r from-blue-600 to-indigo-600 rounded-xl blur opacity-75 group-hover:opacity-100 transition duration-300"></div>
                  <div className="relative bg-gradient-to-r from-blue-600 to-indigo-600 p-3 rounded-xl shadow-lg">
                    <Cloud className="h-6 w-6 text-white" />
                  </div>
                </div>
                <div className="ml-4">
                  <span className="text-2xl font-bold bg-gradient-to-r from-slate-800 to-slate-600 bg-clip-text text-transparent">Neturra</span>
                </div>
              </div>
              
              <nav className="ml-12 flex space-x-2">
                {navigation.map((item) => {
                  const isActive = location.pathname === item.href;
                  return (
                    <Link
                      key={item.name}
                      to={item.href}
                      className={`
                        relative px-5 py-3 rounded-xl font-semibold text-sm transition-all duration-300 flex items-center space-x-2 group
                        ${
                          isActive
                            ? 'bg-gradient-to-r from-blue-500 to-indigo-600 text-white shadow-lg shadow-blue-500/30 scale-105'
                            : 'text-slate-600 hover:text-slate-900 hover:bg-white/70 hover:shadow-lg hover:scale-105'
                        }
                      `}
                    >
                      <item.icon className="h-4 w-4" />
                      <span>{item.name}</span>
                      {isActive && (
                        <div className="absolute inset-0 bg-gradient-to-r from-blue-500 to-indigo-600 rounded-xl blur opacity-30 -z-10 animate-pulse"></div>
                      )}
                    </Link>
                  );
                })}
              </nav>
            </div>

            {/* Right side - Search and User */}
            <div className="flex items-center space-x-6">
              {/* Search */}
              <div className="relative group">
                <div className="absolute inset-y-0 left-0 pl-4 flex items-center pointer-events-none">
                  <Search className="h-4 w-4 text-slate-400 group-focus-within:text-blue-500 transition-colors" />
                </div>
                <input
                  type="text"
                  placeholder="Search resources..."
                  className="block w-72 pl-12 pr-4 py-3 border border-slate-200/60 rounded-xl leading-5 bg-white/70 backdrop-blur-sm placeholder-slate-400 focus:outline-none focus:bg-white focus:border-blue-500 focus:ring-4 focus:ring-blue-500/20 text-sm transition-all duration-300 shadow-sm hover:shadow-md"
                />
              </div>

              {/* Progress Monitor */}
              <button 
                onClick={toggleProgressSidebar}
                className="relative p-3 text-slate-400 hover:text-slate-600 hover:bg-white/70 rounded-xl transition-all duration-300 hover:scale-110 group"
              >
                <Activity className="h-5 w-5" />
                {activeProgressItems.length > 0 && (
                  <span className="absolute top-2 right-2 flex h-2.5 w-2.5 rounded-full bg-blue-500 ring-2 ring-white">
                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-blue-400 opacity-75"></span>
                    <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-blue-500"></span>
                  </span>
                )}
                <div className="absolute inset-0 bg-white/20 rounded-xl opacity-0 group-hover:opacity-100 transition-opacity duration-300"></div>
              </button>

              {/* Notifications */}
              <button className="relative p-3 text-slate-400 hover:text-slate-600 hover:bg-white/70 rounded-xl transition-all duration-300 hover:scale-110 group">
                <Bell className="h-5 w-5" />
                <span className="absolute top-2 right-2 block h-2.5 w-2.5 rounded-full bg-red-500 ring-2 ring-white animate-pulse"></span>
                <div className="absolute inset-0 bg-white/20 rounded-xl opacity-0 group-hover:opacity-100 transition-opacity duration-300"></div>
              </button>

              {/* User Menu */}
              <div className="relative">
                <button className="flex items-center space-x-3 p-3 rounded-xl hover:bg-white/70 transition-all duration-300 hover:scale-105 group">
                  <div className="h-10 w-10 rounded-full bg-gradient-to-r from-blue-500 to-indigo-600 flex items-center justify-center shadow-lg group-hover:shadow-xl transition-shadow">
                    <User className="h-4 w-4 text-white" />
                  </div>
                  <div className="hidden md:block text-left">
                    <div className="text-sm font-semibold text-slate-900">Admin User</div>
                    <div className="text-xs text-slate-500">System Administrator</div>
                  </div>
                  <ChevronDown className="h-4 w-4 text-slate-400 group-hover:text-slate-600 transition-colors" />
                </button>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className={`max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 transition-all duration-300 ${
        isProgressSidebarOpen ? 'mr-96' : ''
      }`}>
        <div className="animate-fade-in">
          {children}
        </div>
      </main>
      
      {/* Progress Sidebar */}
      <ProgressSidebar 
        isOpen={isProgressSidebarOpen} 
        onClose={() => toggleProgressSidebar()} 
      />
    </div>
  );
};

export default Layout;
