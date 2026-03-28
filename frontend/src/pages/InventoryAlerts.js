import React, { useState, useEffect } from 'react';
import { Row, Col, Card, Table, Badge, Button, Form, Tab, Tabs } from 'react-bootstrap';
import { FiAlertTriangle, FiClock, FiPackage, FiRefreshCw, FiFilter } from 'react-icons/fi';
import LoadingSpinner from '../components/LoadingSpinner';
import AlertCard from '../components/AlertCard';
import { getAlerts, getInventory, getExpiryRisksCached, runAnalysisSync } from '../services/api';

const InventoryAlerts = () => {
  const [loading, setLoading] = useState(true);
  const [alerts, setAlerts] = useState([]);
  const [inventory, setInventory] = useState([]);
  const [expiryRisks, setExpiryRisks] = useState([]);
  const [filterType, setFilterType] = useState('all');

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      // Fetch fast data first
      const [alertsData, inventoryData] = await Promise.all([
        getAlerts(),
        getInventory()
      ]);
      setAlerts(alertsData);
      setInventory(inventoryData);
      
      // Try to get cached expiry risks
      const cachedExpiry = await getExpiryRisksCached();
      if (cachedExpiry && cachedExpiry.length > 0) {
        setExpiryRisks(cachedExpiry);
      } else {
        // Run analysis to get expiry risks
        const analysis = await runAnalysisSync();
        setExpiryRisks(analysis.expiry_risks || []);
      }
    } catch (err) {
      console.error('Failed to load data:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return <LoadingSpinner message="Loading inventory alerts..." />;
  }

  // Filter alerts by type
  const filteredAlerts = filterType === 'all' 
    ? alerts 
    : alerts.filter(a => a.alert_type === filterType);

  // Expiry risks can come from either analysis endpoint or alert stream.
  // Use alert stream as fallback so UI remains consistent with System Alerts.
  const expiryAlerts = alerts.filter(a => a.alert_type === 'expiry_risk');
  const expiryFromAlerts = expiryAlerts.map((a) => {
    const dayMatch = a.message?.match(/(\d+)/);
    const days = dayMatch ? parseInt(dayMatch[1], 10) : null;
    const severityToScore = {
      critical: 90,
      high: 70,
      medium: 45,
      low: 20
    };

    return {
      sku: a.sku,
      item_name: a.item_name,
      days_until_expiry: days,
      risk_score: severityToScore[a.severity] || 30,
      risk_level: a.severity,
      recommended_action: a.recommended_action
    };
  });
  const displayExpiryRisks = expiryRisks.length > 0 ? expiryRisks : expiryFromAlerts;

  // Categorize inventory by stock status
  const lowStockItems = inventory.filter(i => i.quantity <= i.reorder_level);
  const outOfStockItems = inventory.filter(i => i.quantity === 0);
  const healthyItems = inventory.filter(i => i.quantity > i.reorder_level * 2);

  const getSeverityBadge = (severity) => {
    const variants = {
      critical: 'danger',
      high: 'danger',
      medium: 'warning',
      low: 'success'
    };
    return <Badge bg={variants[severity] || 'secondary'}>{severity}</Badge>;
  };

  return (
    <div>
      {/* Page Header */}
      <div className="page-header d-flex justify-content-between align-items-center">
        <div>
          <h1>Inventory & Expiry Alerts</h1>
          <p>Monitor stock levels and expiration risks</p>
        </div>
        <Button variant="primary" onClick={fetchData}>
          <FiRefreshCw className="me-2" /> Refresh Alerts
        </Button>
      </div>

      {/* Summary Cards */}
      <Row className="g-4 mb-4">
        <Col md={3}>
          <Card className="border-danger h-100">
            <Card.Body className="text-center">
              <FiAlertTriangle size={32} className="text-danger mb-2" />
              <h2 className="text-danger mb-1">{outOfStockItems.length}</h2>
              <small className="text-muted">Out of Stock</small>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3}>
          <Card className="border-warning h-100">
            <Card.Body className="text-center">
              <FiPackage size={32} className="text-warning mb-2" />
              <h2 className="text-warning mb-1">{lowStockItems.length}</h2>
              <small className="text-muted">Low Stock</small>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3}>
          <Card className="border-info h-100">
            <Card.Body className="text-center">
              <FiClock size={32} className="text-info mb-2" />
              <h2 className="text-info mb-1">{displayExpiryRisks.length}</h2>
              <small className="text-muted">Expiry Risk</small>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3}>
          <Card className="border-success h-100">
            <Card.Body className="text-center">
              <FiPackage size={32} className="text-success mb-2" />
              <h2 className="text-success mb-1">{healthyItems.length}</h2>
              <small className="text-muted">Healthy Stock</small>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* Tabs for different views */}
      <Card>
        <Card.Body>
          <Tabs defaultActiveKey="alerts" className="mb-4">
            {/* System Alerts Tab */}
            <Tab eventKey="alerts" title={`System Alerts (${alerts.length})`}>
              <div className="mb-3 d-flex gap-2 align-items-center">
                <FiFilter />
                <Form.Select 
                  style={{ width: 200 }}
                  value={filterType}
                  onChange={(e) => setFilterType(e.target.value)}
                >
                  <option value="all">All Alerts</option>
                  <option value="low_stock">Low Stock</option>
                  <option value="near_reorder">Near Reorder</option>
                  <option value="out_of_stock">Out of Stock</option>
                  <option value="expiry_risk">Expiry Risk</option>
                  <option value="overstock">Overstock</option>
                </Form.Select>
              </div>
              
              {filteredAlerts.length > 0 ? (
                <div>
                  {filteredAlerts.map((alert, index) => (
                    <AlertCard key={index} alert={alert} />
                  ))}
                </div>
              ) : (
                <div className="text-center py-5 text-muted">
                  <FiPackage size={48} className="mb-3" />
                  <h5>No Alerts</h5>
                  <p>All inventory levels are healthy!</p>
                </div>
              )}
            </Tab>

            {/* Low Stock Tab */}
            <Tab eventKey="lowstock" title={`Low Stock (${lowStockItems.length})`}>
              <Table hover responsive>
                <thead>
                  <tr>
                    <th>SKU</th>
                    <th>Product Name</th>
                    <th>Category</th>
                    <th>Current Stock</th>
                    <th>Reorder Level</th>
                    <th>Status</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {lowStockItems.map((item, index) => (
                    <tr key={index}>
                      <td><code>{item.sku}</code></td>
                      <td>{item.name}</td>
                      <td>{item.category}</td>
                      <td className="text-danger fw-bold">{item.quantity}</td>
                      <td>{item.reorder_level}</td>
                      <td>
                        {item.quantity === 0 ? (
                          <Badge bg="danger">Out of Stock</Badge>
                        ) : (
                          <Badge bg="warning" text="dark">Low Stock</Badge>
                        )}
                      </td>
                      <td>
                        <Button size="sm" variant="outline-primary">
                          Create PO
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </Table>
              {lowStockItems.length === 0 && (
                <div className="text-center py-4 text-muted">
                  No low stock items
                </div>
              )}
            </Tab>

            {/* Expiry Risk Tab */}
            <Tab eventKey="expiry" title={`Expiry Risk (${displayExpiryRisks.length})`}>
              {displayExpiryRisks.length > 0 ? (
                <Table hover responsive>
                  <thead>
                    <tr>
                      <th>SKU</th>
                      <th>Product Name</th>
                      <th>Days Until Expiry</th>
                      <th>Risk Score</th>
                      <th>Risk Level</th>
                      <th>Recommended Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {displayExpiryRisks.map((item, index) => (
                      <tr key={index}>
                        <td><code>{item.sku}</code></td>
                        <td>{item.item_name}</td>
                        <td>{item.days_until_expiry ?? '-'} days</td>
                        <td>
                          <div className="d-flex align-items-center gap-2">
                            <div 
                              className="progress" 
                              style={{ width: 60, height: 8 }}
                            >
                              <div 
                                className={`progress-bar ${
                                  item.risk_score > 60 ? 'bg-danger' : 
                                  item.risk_score > 30 ? 'bg-warning' : 'bg-success'
                                }`}
                                style={{ width: `${item.risk_score}%` }}
                              />
                            </div>
                            <span>{item.risk_score}</span>
                          </div>
                        </td>
                        <td>
                          <Badge bg={
                            String(item.risk_level).toLowerCase() === 'critical' ? 'danger' :
                            String(item.risk_level).toLowerCase() === 'high' ? 'danger' : 
                            String(item.risk_level).toLowerCase() === 'medium' ? 'warning' : 'success'
                          }>
                            {item.risk_level}
                          </Badge>
                        </td>
                        <td>
                          <small>{item.recommended_action}</small>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </Table>
              ) : (
                <div className="text-center py-5 text-muted">
                  <FiClock size={48} className="mb-3" />
                  <h5>No Expiry Risks</h5>
                  <p>All products have healthy shelf life remaining.</p>
                </div>
              )}
            </Tab>

            {/* All Inventory Tab */}
            <Tab eventKey="all" title={`All Inventory (${inventory.length})`}>
              <Table hover responsive>
                <thead>
                  <tr>
                    <th>SKU</th>
                    <th>Product Name</th>
                    <th>Category</th>
                    <th>Quantity</th>
                    <th>Unit Price</th>
                    <th>Reorder Level</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {inventory.slice(0, 20).map((item, index) => (
                    <tr key={index}>
                      <td><code>{item.sku}</code></td>
                      <td>{item.name}</td>
                      <td><Badge bg="light" text="dark">{item.category}</Badge></td>
                      <td>{item.quantity}</td>
                      <td>${item.unit_price?.toFixed(2)}</td>
                      <td>{item.reorder_level}</td>
                      <td>
                        {item.quantity === 0 ? (
                          <Badge bg="danger">Out of Stock</Badge>
                        ) : item.quantity <= item.reorder_level ? (
                          <Badge bg="warning" text="dark">Low Stock</Badge>
                        ) : (
                          <Badge bg="success">In Stock</Badge>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </Table>
            </Tab>
          </Tabs>
        </Card.Body>
      </Card>
    </div>
  );
};

export default InventoryAlerts;
