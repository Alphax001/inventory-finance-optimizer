import React from 'react';
import { NavLink } from 'react-router-dom';
import { Nav } from 'react-bootstrap';
import { 
  FiHome, 
  FiUpload, 
  FiTrendingUp, 
  FiShoppingCart, 
  FiAlertTriangle, 
  FiFileText, 
  FiSettings,
  FiBox
} from 'react-icons/fi';

const Sidebar = () => {
  const navItems = [
    { path: '/', icon: <FiHome />, label: 'Dashboard' },
    { path: '/upload', icon: <FiUpload />, label: 'Upload Data' },
    { path: '/forecast', icon: <FiTrendingUp />, label: 'Demand Forecast' },
    { path: '/cross-selling', icon: <FiShoppingCart />, label: 'Cross-Selling' },
    { path: '/alerts', icon: <FiAlertTriangle />, label: 'Inventory Alerts' },
    { path: '/purchase-orders', icon: <FiFileText />, label: 'Purchase Orders' },
    { path: '/settings', icon: <FiSettings />, label: 'Settings' },
  ];

  return (
    <div className="sidebar">
      <div className="sidebar-brand">
        <div className="d-flex align-items-center gap-2">
          <FiBox size={24} color="#60a5fa" />
          <div>
            <h4>Inventory Finance</h4>
            <small>Optimizer System</small>
          </div>
        </div>
      </div>
      
      <Nav className="sidebar-nav flex-column">
        {navItems.map((item) => (
          <Nav.Item key={item.path} className="nav-item">
            <NavLink 
              to={item.path} 
              className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
            >
              {item.icon}
              <span>{item.label}</span>
            </NavLink>
          </Nav.Item>
        ))}
      </Nav>
      
      <div className="sidebar-footer p-3 mt-auto" style={{ position: 'absolute', bottom: 0, width: '100%' }}>
        <div className="text-center">
          <small style={{ color: 'rgba(255,255,255,0.5)' }}>
            v1.0.0 • Store Manager
          </small>
        </div>
      </div>
    </div>
  );
};

export default Sidebar;
