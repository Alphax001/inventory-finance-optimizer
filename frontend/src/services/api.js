import axios from 'axios';

const API_BASE_URL = 'http://127.0.0.1:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Health check
export const checkHealth = async () => {
  const response = await api.get('/health');
  return response.data;
};

// Fast Dashboard Summary (no heavy analysis)
export const getDashboardSummary = async () => {
  const response = await api.get('/api/dashboard-summary');
  return response.data;
};

// Dashboard / Analysis (with caching - only runs heavy analysis if needed)
export const runAnalysisSync = async (forceRefresh = false) => {
  const response = await api.get(`/api/run-analysis-sync?force_refresh=${forceRefresh}`);
  return response.data;
};

// Cached endpoints (instant if analysis was already run)
export const getCrossSellingCached = async () => {
  const response = await api.get('/api/cross-sell-cached');
  return response.data;
};

export const getForecastsCached = async () => {
  const response = await api.get('/api/forecasts-cached');
  return response.data;
};

export const getExpiryRisksCached = async () => {
  const response = await api.get('/api/expiry-risks-cached');
  return response.data;
};

export const runAnalysis = async () => {
  const response = await api.post('/api/run-analysis');
  return response.data;
};

// Inventory
export const getInventory = async () => {
  const response = await api.get('/api/inventory');
  return response.data;
};

export const getInventoryItem = async (id) => {
  const response = await api.get(`/api/inventory/${id}`);
  return response.data;
};

// Alerts
export const getAlerts = async () => {
  const response = await api.get('/api/alerts');
  return response.data;
};

// Forecasts
export const getForecast = async (sku, days = 30) => {
  const response = await api.get(`/api/forecast/${sku}?days=${days}`);
  return response.data;
};

// Purchase Order Suggestions
export const getPurchaseOrderSuggestions = async () => {
  const response = await api.get('/api/purchase-orders/suggestions');
  return response.data;
};

// Upload files
export const uploadSalesCSV = async (file) => {
  const formData = new FormData();
  formData.append('file', file);
  const response = await api.post('/api/upload-sales', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
};

export const uploadInventoryCSV = async (file) => {
  const formData = new FormData();
  formData.append('file', file);
  const response = await api.post('/api/upload-inventory', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
};

// Analysis Results
export const getAnalysisResults = async () => {
  const response = await api.get('/api/analysis-results');
  return response.data;
};

// ============================================================================
// EMAIL NOTIFICATION API
// ============================================================================

// Get email settings
export const getEmailSettings = async () => {
  const response = await api.get('/api/email/settings');
  return response.data;
};

// Update email settings
export const updateEmailSettings = async (settings) => {
  const response = await api.put('/api/email/settings', settings);
  return response.data;
};

// Send alert email
export const sendAlertEmail = async (recipientEmail, alertTypes = null, severityFilter = null) => {
  const response = await api.post('/api/email/send-alerts', {
    recipient_email: recipientEmail,
    alert_types: alertTypes,
    severity_filter: severityFilter
  });
  return response.data;
};

// Send test email
export const sendTestEmail = async (recipientEmail) => {
  const response = await api.post('/api/email/test', {
    recipient_email: recipientEmail
  });
  return response.data;
};

// Preview email template (returns HTML)
export const getEmailPreview = async () => {
  const response = await api.get('/api/email/preview');
  return response.data;
};

// Send only expiry alerts
export const sendExpiryAlertsEmail = async (recipientEmail) => {
  const response = await api.post('/api/email/send-expiry-alerts', {
    recipient_email: recipientEmail
  });
  return response.data;
};

// Send only reorder/low stock alerts
export const sendReorderAlertsEmail = async (recipientEmail) => {
  const response = await api.post('/api/email/send-reorder-alerts', {
    recipient_email: recipientEmail
  });
  return response.data;
};

export default api;
