import React, { useState, useEffect } from 'react';
import { Row, Col, Card, Form, Button, Alert, Tab, Tabs, Modal, Spinner } from 'react-bootstrap';
import { FiSettings, FiSave, FiRefreshCw, FiDatabase, FiMail, FiClock, FiSend, FiEye, FiCheck, FiX } from 'react-icons/fi';
import { getEmailSettings, updateEmailSettings, sendTestEmail, sendAlertEmail, sendExpiryAlertsEmail, sendReorderAlertsEmail } from '../services/api';

const Settings = () => {
  const [saved, setSaved] = useState(false);
  const [loading, setLoading] = useState(false);
  const [emailStatus, setEmailStatus] = useState({ show: false, success: false, message: '' });
  const [showPreview, setShowPreview] = useState(false);
  const [previewHtml, setPreviewHtml] = useState('');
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
    
    // Email Settings (from backend)
    emailNotifications: false,
    emailAddress: '',
    alertFrequency: 'daily',
    smtpHost: 'smtp.gmail.com',
    smtpPort: 587,
    smtpUsername: '',
    smtpPassword: '',
    fromEmail: '',
    fromName: 'Inventory Alert System',
    emailConfigured: false,
    
    // System Settings
    autoRefresh: true,
    refreshInterval: 5,
    currency: 'USD',
    timezone: 'America/New_York'
  });

  // Load email settings from backend on component mount
  useEffect(() => {
    const loadEmailSettings = async () => {
      try {
        const emailSettings = await getEmailSettings();
        setSettings(prev => ({
          ...prev,
          emailNotifications: emailSettings.enabled,
          smtpHost: emailSettings.smtp_host,
          smtpPort: emailSettings.smtp_port,
          fromEmail: emailSettings.from_email,
          fromName: emailSettings.from_name,
          emailConfigured: emailSettings.is_configured
        }));
      } catch (error) {
        console.error('Failed to load email settings:', error);
      }
    };

    // Load local settings from localStorage
    const savedSettings = localStorage.getItem('appSettings');
    if (savedSettings) {
      const parsed = JSON.parse(savedSettings);
      setSettings(prev => ({ ...prev, ...parsed }));
    }

    loadEmailSettings();
  }, []);

  const handleChange = (field, value) => {
    setSettings(prev => ({ ...prev, [field]: value }));
    setSaved(false);
  };

  const handleSave = async () => {
    setLoading(true);
    try {
      // Save email settings to backend
      await updateEmailSettings({
        smtp_host: settings.smtpHost,
        smtp_port: settings.smtpPort,
        smtp_username: settings.smtpUsername,
        smtp_password: settings.smtpPassword,
        from_email: settings.fromEmail,
        from_name: settings.fromName,
        enabled: settings.emailNotifications
      });

      // Save other settings to localStorage
      localStorage.setItem('appSettings', JSON.stringify(settings));
      
      setSaved(true);
      setEmailStatus({ show: true, success: true, message: 'Settings saved successfully!' });
      setTimeout(() => {
        setSaved(false);
        setEmailStatus({ show: false, success: false, message: '' });
      }, 3000);
    } catch (error) {
      setEmailStatus({ 
        show: true, 
        success: false, 
        message: 'Failed to save settings: ' + (error.response?.data?.detail || error.message) 
      });
    } finally {
      setLoading(false);
    }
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
      emailNotifications: false,
      emailAddress: '',
      alertFrequency: 'daily',
      smtpHost: 'smtp.gmail.com',
      smtpPort: 587,
      smtpUsername: '',
      smtpPassword: '',
      fromEmail: '',
      fromName: 'Inventory Alert System',
      autoRefresh: true,
      refreshInterval: 5,
      currency: 'USD',
      timezone: 'America/New_York'
    };
    setSettings(defaults);
  };

  const handleTestEmail = async () => {
    if (!settings.emailAddress) {
      setEmailStatus({ show: true, success: false, message: 'Please enter an email address to send test email.' });
      return;
    }

    setLoading(true);
    try {
      const result = await sendTestEmail(settings.emailAddress);
      setEmailStatus({ 
        show: true, 
        success: result.success, 
        message: result.message 
      });
    } catch (error) {
      setEmailStatus({ 
        show: true, 
        success: false, 
        message: 'Failed to send test email: ' + (error.response?.data?.detail || error.message) 
      });
    } finally {
      setLoading(false);
    }
  };

  const handleSendAlerts = async (type) => {
    if (!settings.emailAddress) {
      setEmailStatus({ show: true, success: false, message: 'Please enter an email address.' });
      return;
    }

    setLoading(true);
    try {
      let result;
      if (type === 'expiry') {
        result = await sendExpiryAlertsEmail(settings.emailAddress);
      } else if (type === 'reorder') {
        result = await sendReorderAlertsEmail(settings.emailAddress);
      } else {
        result = await sendAlertEmail(settings.emailAddress);
      }
      
      setEmailStatus({ 
        show: true, 
        success: result.success, 
        message: result.success 
          ? `${result.alerts_sent} alert(s) sent successfully to ${settings.emailAddress}` 
          : result.message 
      });
    } catch (error) {
      setEmailStatus({ 
        show: true, 
        success: false, 
        message: 'Failed to send alerts: ' + (error.response?.data?.detail || error.message) 
      });
    } finally {
      setLoading(false);
    }
  };

  const handlePreviewEmail = async () => {
    setLoading(true);
    try {
      const response = await fetch('http://127.0.0.1:8000/api/email/preview');
      const html = await response.text();
      setPreviewHtml(html);
      setShowPreview(true);
    } catch (error) {
      setEmailStatus({ 
        show: true, 
        success: false, 
        message: 'Failed to load preview: ' + error.message 
      });
    } finally {
      setLoading(false);
    }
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
          <Button variant={saved ? "success" : "primary"} onClick={handleSave} disabled={loading}>
            {loading ? <Spinner size="sm" className="me-2" /> : saved ? <FiCheck className="me-2" /> : <FiSave className="me-2" />}
            {saved ? 'Saved!' : 'Save Settings'}
          </Button>
        </div>
      </div>

      {emailStatus.show && (
        <Alert variant={emailStatus.success ? "success" : "danger"} className="mb-4" dismissible onClose={() => setEmailStatus({ show: false })}>
          {emailStatus.success ? <FiCheck className="me-2" /> : <FiX className="me-2" />}
          {emailStatus.message}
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

            {/* Email Notification Settings */}
            <Tab eventKey="notifications" title={<><FiMail className="me-2" /> Email Notifications</>}>
              <Row>
                <Col md={12}>
                  <Alert variant="info" className="mb-4">
                    <strong>Email Notifications:</strong> Send professional HTML alerts for near-expiry stocks and low stock items.
                    {settings.emailConfigured ? (
                      <span className="text-success ms-2">✓ Email is configured</span>
                    ) : (
                      <span className="text-warning ms-2">⚠ Please configure SMTP settings below</span>
                    )}
                  </Alert>
                </Col>
              </Row>

              {/* Enable/Disable Toggle */}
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

              {/* Recipient Email */}
              <Row>
                <Col md={6}>
                  <Form.Group className="mb-4">
                    <Form.Label>Recipient Email Address</Form.Label>
                    <Form.Control
                      type="email"
                      value={settings.emailAddress}
                      onChange={(e) => handleChange('emailAddress', e.target.value)}
                      placeholder="admin@company.com"
                    />
                    <Form.Text className="text-muted">
                      Email address to receive inventory alerts
                    </Form.Text>
                  </Form.Group>
                </Col>
                <Col md={6}>
                  <Form.Group className="mb-4">
                    <Form.Label>Alert Frequency</Form.Label>
                    <Form.Select
                      value={settings.alertFrequency}
                      onChange={(e) => handleChange('alertFrequency', e.target.value)}
                    >
                      <option value="realtime">Real-time</option>
                      <option value="hourly">Hourly</option>
                      <option value="daily">Daily</option>
                      <option value="weekly">Weekly</option>
                    </Form.Select>
                  </Form.Group>
                </Col>
              </Row>

              {/* SMTP Configuration */}
              <Card className="mb-4" style={{ backgroundColor: '#f8f9fa' }}>
                <Card.Header>
                  <strong>📧 SMTP Configuration</strong>
                </Card.Header>
                <Card.Body>
                  <Row>
                    <Col md={6}>
                      <Form.Group className="mb-3">
                        <Form.Label>SMTP Host</Form.Label>
                        <Form.Control
                          type="text"
                          value={settings.smtpHost}
                          onChange={(e) => handleChange('smtpHost', e.target.value)}
                          placeholder="smtp.gmail.com"
                        />
                      </Form.Group>
                    </Col>
                    <Col md={6}>
                      <Form.Group className="mb-3">
                        <Form.Label>SMTP Port</Form.Label>
                        <Form.Control
                          type="number"
                          value={settings.smtpPort}
                          onChange={(e) => handleChange('smtpPort', parseInt(e.target.value))}
                          placeholder="587"
                        />
                      </Form.Group>
                    </Col>
                    <Col md={6}>
                      <Form.Group className="mb-3">
                        <Form.Label>SMTP Username</Form.Label>
                        <Form.Control
                          type="text"
                          value={settings.smtpUsername}
                          onChange={(e) => handleChange('smtpUsername', e.target.value)}
                          placeholder="your-email@gmail.com"
                        />
                      </Form.Group>
                    </Col>
                    <Col md={6}>
                      <Form.Group className="mb-3">
                        <Form.Label>SMTP Password / App Password</Form.Label>
                        <Form.Control
                          type="password"
                          value={settings.smtpPassword}
                          onChange={(e) => handleChange('smtpPassword', e.target.value)}
                          placeholder="••••••••"
                        />
                        <Form.Text className="text-muted">
                          For Gmail, use an App Password (not your regular password)
                        </Form.Text>
                      </Form.Group>
                    </Col>
                    <Col md={6}>
                      <Form.Group className="mb-3">
                        <Form.Label>From Email</Form.Label>
                        <Form.Control
                          type="email"
                          value={settings.fromEmail}
                          onChange={(e) => handleChange('fromEmail', e.target.value)}
                          placeholder="alerts@company.com"
                        />
                      </Form.Group>
                    </Col>
                    <Col md={6}>
                      <Form.Group className="mb-3">
                        <Form.Label>From Name</Form.Label>
                        <Form.Control
                          type="text"
                          value={settings.fromName}
                          onChange={(e) => handleChange('fromName', e.target.value)}
                          placeholder="Inventory Alert System"
                        />
                      </Form.Group>
                    </Col>
                  </Row>
                </Card.Body>
              </Card>

              {/* Email Actions */}
              <Card className="mb-4" style={{ backgroundColor: '#e7f5ff' }}>
                <Card.Header>
                  <strong>📬 Send Alerts Now</strong>
                </Card.Header>
                <Card.Body>
                  <Row className="align-items-center">
                    <Col md={12}>
                      <div className="d-flex flex-wrap gap-2">
                        <Button 
                          variant="outline-primary" 
                          onClick={handlePreviewEmail}
                          disabled={loading}
                        >
                          <FiEye className="me-2" /> Preview Email
                        </Button>
                        <Button 
                          variant="outline-secondary" 
                          onClick={handleTestEmail}
                          disabled={loading || !settings.emailAddress}
                        >
                          <FiSend className="me-2" /> Send Test Email
                        </Button>
                        <Button 
                          variant="warning" 
                          onClick={() => handleSendAlerts('expiry')}
                          disabled={loading || !settings.emailAddress}
                        >
                          <FiMail className="me-2" /> Send Expiry Alerts
                        </Button>
                        <Button 
                          variant="danger" 
                          onClick={() => handleSendAlerts('reorder')}
                          disabled={loading || !settings.emailAddress}
                        >
                          <FiMail className="me-2" /> Send Reorder Alerts
                        </Button>
                        <Button 
                          variant="success" 
                          onClick={() => handleSendAlerts('all')}
                          disabled={loading || !settings.emailAddress}
                        >
                          <FiSend className="me-2" /> Send All Alerts
                        </Button>
                      </div>
                    </Col>
                  </Row>
                </Card.Body>
              </Card>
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

      {/* Email Preview Modal */}
      <Modal show={showPreview} onHide={() => setShowPreview(false)} size="xl">
        <Modal.Header closeButton>
          <Modal.Title>📧 Email Preview</Modal.Title>
        </Modal.Header>
        <Modal.Body style={{ padding: 0, backgroundColor: '#f5f7fa' }}>
          <iframe
            srcDoc={previewHtml}
            style={{ width: '100%', height: '70vh', border: 'none' }}
            title="Email Preview"
          />
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={() => setShowPreview(false)}>
            Close
          </Button>
          <Button 
            variant="primary" 
            onClick={() => { setShowPreview(false); handleSendAlerts('all'); }}
            disabled={!settings.emailAddress}
          >
            <FiSend className="me-2" /> Send This Email
          </Button>
        </Modal.Footer>
      </Modal>
    </div>
  );
};

export default Settings;
