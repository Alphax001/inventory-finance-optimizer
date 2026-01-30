import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import Sidebar from './components/Sidebar';
import Dashboard from './pages/Dashboard';
import UploadData from './pages/UploadData';
import DemandForecast from './pages/DemandForecast';
import CrossSelling from './pages/CrossSelling';
import InventoryAlerts from './pages/InventoryAlerts';
import PurchaseOrders from './pages/PurchaseOrders';
import Settings from './pages/Settings';

function App() {
  return (
    <Router>
      <div className="app-container">
        <Sidebar />
        <main className="main-content">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/upload" element={<UploadData />} />
            <Route path="/forecast" element={<DemandForecast />} />
            <Route path="/cross-selling" element={<CrossSelling />} />
            <Route path="/alerts" element={<InventoryAlerts />} />
            <Route path="/purchase-orders" element={<PurchaseOrders />} />
            <Route path="/settings" element={<Settings />} />
          </Routes>
        </main>
      </div>
    </Router>
  );
}

export default App;
