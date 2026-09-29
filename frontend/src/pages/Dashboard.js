import React, { useState, useEffect } from 'react';
import { Row, Col, Card, Table, Button, Alert } from 'react-bootstrap';
import { 
  FiPackage, 
  FiAlertTriangle, 
  FiClock, 
  FiShoppingCart,
  FiRefreshCw,
  FiTrendingUp
} from 'react-icons/fi';
import { XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar } from 'recharts';
import KPICard from '../components/KPICard';
import LoadingSpinner from '../components/LoadingSpinner';
import { getDashboardSummary, runAnalysisSync, getAlerts } from '../services/api';

const Dashboard = () => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [summaryData, setSummaryData] = useState(null);
  const [analysisData, setAnalysisData] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [crossSellData, setCrossSellData] = useState(null);

  // Fast initial load - just summary
  const fetchSummary = async () => {
    setLoading(true);
    setError(null);
    try {
      const [summary, alertsData] = await Promise.all([
        getDashboardSummary(),
        getAlerts()
      ]);
      setSummaryData(summary);
      setAlerts(alertsData);
    } catch (err) {
      setError('Failed to load dashboard data. Make sure the backend is running.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  // Load heavy analysis in background (cached if already run)
  const fetchAnalysis = async (forceRefresh = false) => {
    try {
      const analysis = await runAnalysisSync(forceRefresh);
      setAnalysisData(analysis);
      setCrossSellData(analysis.cross_sell_recommendations);
    } catch (err) {
      console.error('Analysis load error:', err);
    }
  };

  useEffect(() => {
    fetchSummary();
    // Load analysis in background after summary
    fetchAnalysis();
  }, []);

  const handleRefresh = () => {
    fetchSummary();
    fetchAnalysis(true); // Force refresh analysis
  };

  if (loading) {
    return <LoadingSpinner message="Loading dashboard data..." />;
  }

  if (error) {
    return (
      <div>
        <div className="page-header">
          <h1>Dashboard Overview</h1>
          <p>Real-time inventory and financial insights</p>
        </div>
        <Alert variant="danger">
          {error}
          <Button variant="outline-danger" size="sm" className="ms-3" onClick={handleRefresh}>
            <FiRefreshCw className="me-2" /> Retry
          </Button>
        </Alert>
      </div>
    );
  }

  // Use fast summary or fall back to full analysis data
  const inventory_summary = summaryData?.inventory_summary || analysisData?.inventory_summary;
  const alerts_summary = summaryData?.alerts_summary || analysisData?.alerts_summary;
  const demand_forecasts = analysisData?.demand_forecasts || [];
  const cross_sell_recommendations = crossSellData || analysisData?.cross_sell_recommendations;

  // Prepare chart data
  const forecastChartData = demand_forecasts?.slice(0, 10).map(f => ({
    name: f.sku.split('-').pop(),
    demand: Math.round(f.avg_predicted_demand),
    total: Math.round(f.total_predicted_demand / 100)
  })) || [];


  return (
    <div>
      {/* Page Header */}
      <div className="page-header d-flex justify-content-between align-items-center">
        <div>
          <h1>Dashboard Overview</h1>
          <p>Real-time inventory and financial insights</p>
        </div>
        <Button variant="primary" onClick={handleRefresh}>
          <FiRefreshCw className="me-2" /> Refresh Data
        </Button>
      </div>

      {/* KPI Cards */}
      <Row className="g-4 mb-4">
        <Col md={6} lg={3}>
          <KPICard
            title="Total Products"
            value={inventory_summary?.total_items || 0}
            icon={<FiPackage />}
            variant="primary"
            subtitle="In inventory"
          />
        </Col>
        <Col md={6} lg={3}>
          <KPICard
            title="Low Stock Alerts"
            value={alerts_summary?.reorder_needed || alerts.filter(a => a.alert_type === 'low_stock').length}
            icon={<FiAlertTriangle />}
            variant="warning"
            subtitle="Items need reorder"
          />
        </Col>
        <Col md={6} lg={3}>
          <KPICard
            title="Expiry Risk Items"
            value={alerts_summary?.high_risk_expiry || 0}
            icon={<FiClock />}
            variant="danger"
            subtitle="Near expiration"
          />
        </Col>
        <Col md={6} lg={3}>
          <KPICard
            title="Total Inventory Value"
            value={`$${Number(inventory_summary?.total_inventory_value || 0).toLocaleString()}`}
            icon={<FiShoppingCart />}
            variant="success"
            subtitle="Current stock value"
          />
        </Col>
      </Row>

      {/* Charts Row */}
      <Row className="g-4 mb-4">
        <Col lg={8}>
          <Card>
            <Card.Header className="d-flex justify-content-between align-items-center">
              <span><FiTrendingUp className="me-2" /> Demand Forecast (Top 10 SKUs)</span>
              {!analysisData && <small className="text-muted">Loading forecast data...</small>}
            </Card.Header>
            <Card.Body>
              <div style={{ height: 300 }}>
                {forecastChartData.length > 0 ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={forecastChartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                      <YAxis tick={{ fontSize: 12 }} />
                      <Tooltip />
                      <Bar dataKey="demand" fill="#2563eb" name="Avg Daily Demand" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="d-flex align-items-center justify-content-center h-100">
                    <div className="text-center text-muted">
                      <FiTrendingUp size={32} className="mb-2" />
                      <p>Computing demand forecasts...</p>
                      <small>This uses AI analysis and may take 10-15 seconds</small>
                    </div>
                  </div>
                )}
              </div>
            </Card.Body>
          </Card>
        </Col>
        <Col lg={4}>
          <Card className="h-100">
            <Card.Header>
              <FiPackage className="me-2" /> Inventory by Category
            </Card.Header>
            <Card.Body>
              <div className="category-list">
                {inventory_summary?.categories?.slice(0, 8).map((cat, index) => (
                  <div key={cat} className="d-flex justify-content-between align-items-center mb-3">
                    <span>{cat}</span>
                    <div className="progress flex-grow-1 mx-3" style={{ height: 8 }}>
                      <div 
                        className="progress-bar" 
                        style={{ 
                          width: `${Math.floor(Math.random() * 60) + 20}%`,
                          backgroundColor: ['#2563eb', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4', '#ec4899', '#84cc16'][index % 8]
                        }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* Alerts Table */}
      <Row className="g-4">
        <Col lg={7}>
          <Card>
            <Card.Header>
              <FiAlertTriangle className="me-2" /> Recent Alerts
            </Card.Header>
            <Card.Body className="p-0">
              {alerts.length > 0 ? (
                <Table hover responsive className="mb-0">
                  <thead>
                    <tr>
                      <th>SKU</th>
                      <th>Item</th>
                      <th>Type</th>
                      <th>Severity</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {alerts.slice(0, 5).map((alert, index) => (
                      <tr key={index}>
                        <td><code>{alert.sku}</code></td>
                        <td>{alert.item_name}</td>
                        <td>{alert.alert_type?.replace('_', ' ')}</td>
                        <td>
                          <span className={`badge badge-${alert.severity}`}>
                            {alert.severity}
                          </span>
                        </td>
                        <td>
                          <small className="text-muted">{alert.recommended_action}</small>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </Table>
              ) : (
                <div className="text-center p-4 text-muted">
                  <FiPackage size={32} className="mb-2" />
                  <p>No alerts at this time. All inventory levels are healthy!</p>
                </div>
              )}
            </Card.Body>
          </Card>
        </Col>

        <Col lg={5}>
          <Card>
            <Card.Header>
              <FiShoppingCart className="me-2" /> Cross-Sell Insights
            </Card.Header>
            <Card.Body>
              {cross_sell_recommendations?.status === 'success' ? (
                <div>
                  <div className="mb-3">
                    <small className="text-muted">
                      {cross_sell_recommendations.summary?.rules_count || 0} association rules found
                    </small>
                  </div>
                  {cross_sell_recommendations.top_rules?.slice(0, 3).map((rule, index) => (
                    <div key={index} className="bundle-card">
                      <div className="d-flex justify-content-between">
                        <div>
                          <small className="text-muted">If customer buys:</small>
                          <div><strong>{rule.if_items?.join(', ')}</strong></div>
                        </div>
                        <div className="text-end">
                          <small className="text-muted">Recommend:</small>
                          <div className="text-primary"><strong>{rule.then_items?.join(', ')}</strong></div>
                        </div>
                      </div>
                      <div className="mt-2 d-flex gap-3">
                        <small>Confidence: <strong>{(rule.confidence * 100).toFixed(0)}%</strong></small>
                        <small>Lift: <strong>{rule.lift?.toFixed(2)}</strong></small>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-center p-3 text-muted">
                  <p>Cross-sell analysis pending. Run analysis to see recommendations.</p>
                </div>
              )}
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default Dashboard;
