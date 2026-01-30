import React, { useState } from 'react';
import { Row, Col, Card, Form, Button, Alert, Tab, Tabs } from 'react-bootstrap';
import { FiSettings, FiSave, FiRefreshCw, FiDatabase, FiMail, FiClock } from 'react-icons/fi';

const Settings = () => {
  const [saved, setSaved] = useState(false);
  const [settings, setSettings] = useState({
    // Inventory Settings
    defaultLeadTime: 7,
    safetyStockPercentage: 20,
    reorderPointMultiplier: 1.5,
    expiryAlertDays: 30,
    lowStockThreshold: 10,
    
    // Analysis Settings
    forecastDays: 30,
    minSupport: 0.15,
    minConfidence: 0.4,
    
    // Email Settings
    emailNotifications: true,
    emailAddress: '',
    alertFrequency: 'daily',
    
    // System Settings
    autoRefresh: true,
    refreshInterval: 5,
    currency: 'USD',
    timezone: 'America/New_York'
  });

  const handleChange = (field, value) => {
    setSettings(prev => ({ ...prev, [field]: value }));
    setSaved(false);
  };

  const handleSave = () => {
    // In production, this would call the API
    localStorage.setItem('appSettings', JSON.stringify(settings));
    setSaved(true);
    setTimeout(() => setSaved(false), 3000);
  };

  const handleReset = () => {
    const defaults = {
      defaultLeadTime: 7,
      safetyStockPercentage: 20,
      reorderPointMultiplier: 1.5,
      expiryAlertDays: 30,
      lowStockThreshold: 10,
      forecastDays: 30,
      minSupport: 0.15,
      minConfidence: 0.4,
      emailNotifications: true,
      emailAddress: '',
      alertFrequency: 'daily',
      autoRefresh: true,
      refreshInterval: 5,
      currency: 'USD',
      timezone: 'America/New_York'
    };
    setSettings(defaults);
  };

  return (
    <div>
      {/* Page Header */}
      <div className="page-header d-flex justify-content-between align-items-center">
        <div>
          <h1>System Settings</h1>
          <p>Configure inventory parameters and notifications</p>
        </div>
        <div className="d-flex gap-2">
          <Button variant="outline-secondary" onClick={handleReset}>
            <FiRefreshCw className="me-2" /> Reset Defaults
          </Button>
          <Button variant="primary" onClick={handleSave}>
            <FiSave className="me-2" /> Save Settings
          </Button>
        </div>
      </div>

      {saved && (
        <Alert variant="success" className="mb-4">
          Settings saved successfully!
        </Alert>
      )}

      <Card>
        <Card.Body>
          <Tabs defaultActiveKey="inventory" className="mb-4">
            {/* Inventory Settings */}
            <Tab eventKey="inventory" title={<><FiDatabase className="me-2" /> Inventory</>}>
              <Row>
                <Col md={6}>
                  <Form.Group className="mb-4">
                    <Form.Label>Default Lead Time (days)</Form.Label>
                    <Form.Control
                      type="number"
                      value={settings.defaultLeadTime}
                      onChange={(e) => handleChange('defaultLeadTime', parseInt(e.target.value))}
                      min="1"
                      max="90"
                    />
                    <Form.Text className="text-muted">
                      Average time from order to delivery
                    </Form.Text>
                  </Form.Group>
                </Col>
                <Col md={6}>
                  <Form.Group className="mb-4">
                    <Form.Label>Safety Stock Percentage (%)</Form.Label>
                    <Form.Control
                      type="number"
                      value={settings.safetyStockPercentage}
                      onChange={(e) => handleChange('safetyStockPercentage', parseInt(e.target.value))}
                      min="0"
                      max="100"
                    />
                    <Form.Text className="text-muted">
                      Extra buffer stock as percentage of average demand
                    </Form.Text>
                  </Form.Group>
                </Col>
                <Col md={6}>
                  <Form.Group className="mb-4">
                    <Form.Label>Reorder Point Multiplier</Form.Label>
                    <Form.Control
                      type="number"
                      step="0.1"
                      value={settings.reorderPointMultiplier}
                      onChange={(e) => handleChange('reorderPointMultiplier', parseFloat(e.target.value))}
                      min="1"
                      max="5"
                    />
                    <Form.Text className="text-muted">
                      Multiplier for calculating reorder point (lead time × daily demand × multiplier)
                    </Form.Text>
                  </Form.Group>
                </Col>
                <Col md={6}>
                  <Form.Group className="mb-4">
                    <Form.Label>Expiry Alert Days</Form.Label>
                    <Form.Control
                      type="number"
                      value={settings.expiryAlertDays}
                      onChange={(e) => handleChange('expiryAlertDays', parseInt(e.target.value))}
                      min="1"
                      max="365"
                    />
                    <Form.Text className="text-muted">
                      Days before expiry to trigger alert
                    </Form.Text>
                  </Form.Group>
                </Col>
                <Col md={6}>
                  <Form.Group className="mb-4">
                    <Form.Label>Low Stock Threshold</Form.Label>
                    <Form.Control
                      type="number"
                      value={settings.lowStockThreshold}
                      onChange={(e) => handleChange('lowStockThreshold', parseInt(e.target.value))}
                      min="1"
                    />
                    <Form.Text className="text-muted">
                      Minimum stock level before low stock alert
                    </Form.Text>
                  </Form.Group>
                </Col>
              </Row>
            </Tab>

            {/* Analysis Settings */}
            <Tab eventKey="analysis" title={<><FiSettings className="me-2" /> Analysis</>}>
              <Row>
                <Col md={6}>
                  <Form.Group className="mb-4">
                    <Form.Label>Forecast Period (days)</Form.Label>
                    <Form.Control
                      type="number"
                      value={settings.forecastDays}
                      onChange={(e) => handleChange('forecastDays', parseInt(e.target.value))}
                      min="7"
                      max="365"
                    />
                    <Form.Text className="text-muted">
                      Number of days to forecast demand
                    </Form.Text>
                  </Form.Group>
                </Col>
                <Col md={6}>
                  <Form.Group className="mb-4">
                    <Form.Label>Minimum Support (Apriori)</Form.Label>
                    <Form.Control
                      type="number"
                      step="0.01"
                      value={settings.minSupport}
                      onChange={(e) => handleChange('minSupport', parseFloat(e.target.value))}
                      min="0.01"
                      max="1"
                    />
                    <Form.Text className="text-muted">
                      Minimum support threshold for cross-sell analysis (0.01 - 1.0)
                    </Form.Text>
                  </Form.Group>
                </Col>
                <Col md={6}>
                  <Form.Group className="mb-4">
                    <Form.Label>Minimum Confidence (Apriori)</Form.Label>
                    <Form.Control
                      type="number"
                      step="0.01"
                      value={settings.minConfidence}
                      onChange={(e) => handleChange('minConfidence', parseFloat(e.target.value))}
                      min="0.1"
                      max="1"
                    />
                    <Form.Text className="text-muted">
                      Minimum confidence threshold for association rules (0.1 - 1.0)
                    </Form.Text>
                  </Form.Group>
                </Col>
              </Row>
            </Tab>

            {/* Notification Settings */}
            <Tab eventKey="notifications" title={<><FiMail className="me-2" /> Notifications</>}>
              <Row>
                <Col md={6}>
                  <Form.Group className="mb-4">
                    <Form.Check
                      type="switch"
                      id="emailNotifications"
                      label="Enable Email Notifications"
                      checked={settings.emailNotifications}
                      onChange={(e) => handleChange('emailNotifications', e.target.checked)}
                    />
                  </Form.Group>
                </Col>
              </Row>
              <Row>
                <Col md={6}>
                  <Form.Group className="mb-4">
                    <Form.Label>Email Address</Form.Label>
                    <Form.Control
                      type="email"
                      value={settings.emailAddress}
                      onChange={(e) => handleChange('emailAddress', e.target.value)}
                      placeholder="admin@company.com"
                      disabled={!settings.emailNotifications}
                    />
                  </Form.Group>
                </Col>
                <Col md={6}>
                  <Form.Group className="mb-4">
                    <Form.Label>Alert Frequency</Form.Label>
                    <Form.Select
                      value={settings.alertFrequency}
                      onChange={(e) => handleChange('alertFrequency', e.target.value)}
                      disabled={!settings.emailNotifications}
                    >
                      <option value="realtime">Real-time</option>
                      <option value="hourly">Hourly</option>
                      <option value="daily">Daily</option>
                      <option value="weekly">Weekly</option>
                    </Form.Select>
                  </Form.Group>
                </Col>
              </Row>
            </Tab>

            {/* System Settings */}
            <Tab eventKey="system" title={<><FiClock className="me-2" /> System</>}>
              <Row>
                <Col md={6}>
                  <Form.Group className="mb-4">
                    <Form.Check
                      type="switch"
                      id="autoRefresh"
                      label="Auto-refresh Dashboard"
                      checked={settings.autoRefresh}
                      onChange={(e) => handleChange('autoRefresh', e.target.checked)}
                    />
                  </Form.Group>
                </Col>
              </Row>
              <Row>
                <Col md={6}>
                  <Form.Group className="mb-4">
                    <Form.Label>Refresh Interval (minutes)</Form.Label>
                    <Form.Control
                      type="number"
                      value={settings.refreshInterval}
                      onChange={(e) => handleChange('refreshInterval', parseInt(e.target.value))}
                      min="1"
                      max="60"
                      disabled={!settings.autoRefresh}
                    />
                  </Form.Group>
                </Col>
                <Col md={6}>
                  <Form.Group className="mb-4">
                    <Form.Label>Currency</Form.Label>
                    <Form.Select
                      value={settings.currency}
                      onChange={(e) => handleChange('currency', e.target.value)}
                    >
                      <option value="USD">USD ($)</option>
                      <option value="EUR">EUR (€)</option>
                      <option value="GBP">GBP (£)</option>
                      <option value="INR">INR (₹)</option>
                    </Form.Select>
                  </Form.Group>
                </Col>
                <Col md={6}>
                  <Form.Group className="mb-4">
                    <Form.Label>Timezone</Form.Label>
                    <Form.Select
                      value={settings.timezone}
                      onChange={(e) => handleChange('timezone', e.target.value)}
                    >
                      <option value="America/New_York">Eastern Time (ET)</option>
                      <option value="America/Chicago">Central Time (CT)</option>
                      <option value="America/Denver">Mountain Time (MT)</option>
                      <option value="America/Los_Angeles">Pacific Time (PT)</option>
                      <option value="Europe/London">London (GMT)</option>
                      <option value="Asia/Kolkata">India (IST)</option>
                    </Form.Select>
                  </Form.Group>
                </Col>
              </Row>
            </Tab>
          </Tabs>
        </Card.Body>
      </Card>

      {/* Database Connection Info */}
      <Card className="mt-4">
        <Card.Header>
          <FiDatabase className="me-2" /> Database Connection
        </Card.Header>
        <Card.Body>
          <Row>
            <Col md={3}>
              <Form.Group className="mb-3">
                <Form.Label>Host</Form.Label>
                <Form.Control type="text" value="localhost" readOnly />
              </Form.Group>
            </Col>
            <Col md={2}>
              <Form.Group className="mb-3">
                <Form.Label>Port</Form.Label>
                <Form.Control type="text" value="5432" readOnly />
              </Form.Group>
            </Col>
            <Col md={3}>
              <Form.Group className="mb-3">
                <Form.Label>Database</Form.Label>
                <Form.Control type="text" value="inventory_db" readOnly />
              </Form.Group>
            </Col>
            <Col md={2}>
              <Form.Group className="mb-3">
                <Form.Label>User</Form.Label>
                <Form.Control type="text" value="postgres" readOnly />
              </Form.Group>
            </Col>
            <Col md={2} className="d-flex align-items-end">
              <Button variant="outline-success" className="mb-3 w-100">
                Test Connection
              </Button>
            </Col>
          </Row>
        </Card.Body>
      </Card>
    </div>
  );
};

export default Settings;
