import React, { useState, useEffect } from 'react';
import { Row, Col, Card, Table, Badge, Button, ProgressBar } from 'react-bootstrap';
import { FiShoppingCart, FiRefreshCw, FiGift, FiArrowRight, FiTrendingUp } from 'react-icons/fi';
import LoadingSpinner from '../components/LoadingSpinner';
import { getCrossSellingCached, runAnalysisSync } from '../services/api';

const CrossSelling = () => {
  const [loading, setLoading] = useState(true);
  const [crossSellData, setCrossSellData] = useState(null);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async (forceRefresh = false) => {
    setLoading(true);
    try {
      // Try cached first
      let data = await getCrossSellingCached();
      
      // If no cache or force refresh, run full analysis
      if (!data || data.status === 'no_cache' || forceRefresh) {
        const analysis = await runAnalysisSync(forceRefresh);
        data = analysis.cross_sell_recommendations;
      }
      setCrossSellData(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return <LoadingSpinner message="Loading cross-sell data..." />;
  }

  const rules = crossSellData?.top_rules || [];
  const summary = crossSellData?.summary || {};

  return (
    <div>
      {/* Page Header */}
      <div className="page-header d-flex justify-content-between align-items-center">
        <div>
          <h1>Cross-Selling Insights</h1>
          <p>Discover product associations using Apriori market basket analysis</p>
        </div>
        <Button variant="primary" onClick={() => fetchData(true)}>
          <FiRefreshCw className="me-2" /> Refresh Analysis
        </Button>
      </div>

      {/* Summary Cards */}
      <Row className="g-4 mb-4">
        <Col md={3}>
          <Card className="text-center h-100">
            <Card.Body>
              <h2 className="text-primary mb-1">{summary.total_transactions || 0}</h2>
              <small className="text-muted">Total Transactions</small>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3}>
          <Card className="text-center h-100">
            <Card.Body>
              <h2 className="text-success mb-1">{summary.frequent_itemsets_count || 0}</h2>
              <small className="text-muted">Frequent Itemsets</small>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3}>
          <Card className="text-center h-100">
            <Card.Body>
              <h2 className="text-info mb-1">{summary.rules_count || 0}</h2>
              <small className="text-muted">Association Rules</small>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3}>
          <Card className="text-center h-100">
            <Card.Body>
              <h2 className="text-warning mb-1">{summary.max_lift?.toFixed(2) || 0}</h2>
              <small className="text-muted">Max Lift Score</small>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* Bundle Cards */}
      <h5 className="mb-3"><FiGift className="me-2" /> Recommended Product Bundles</h5>
      <Row className="g-4 mb-4">
        {rules.slice(0, 4).map((rule, index) => (
          <Col md={6} lg={3} key={index}>
            <Card className="bundle-card h-100">
              <Card.Body>
                <div className="text-center mb-3">
                  <Badge bg="primary" className="mb-2">Bundle #{index + 1}</Badge>
                </div>
                
                <div className="mb-3">
                  <small className="text-muted d-block">Customer Buys:</small>
                  <div className="bg-white rounded p-2 mt-1">
                    {rule.if_items?.map((item, i) => (
                      <Badge key={i} bg="secondary" className="me-1 mb-1">{item}</Badge>
                    ))}
                  </div>
                </div>

                <div className="text-center my-2">
                  <FiArrowRight className="text-primary" size={20} />
                </div>

                <div className="mb-3">
                  <small className="text-muted d-block">Recommend:</small>
                  <div className="bg-white rounded p-2 mt-1">
                    {rule.then_items?.map((item, i) => (
                      <Badge key={i} bg="success" className="me-1 mb-1">{item}</Badge>
                    ))}
                  </div>
                </div>

                <hr />
                
                <div className="d-flex justify-content-between">
                  <div>
                    <small className="text-muted d-block">Confidence</small>
                    <strong>{(rule.confidence * 100).toFixed(0)}%</strong>
                  </div>
                  <div>
                    <small className="text-muted d-block">Lift</small>
                    <strong className="text-primary">{rule.lift?.toFixed(2)}</strong>
                  </div>
                  <div>
                    <small className="text-muted d-block">Support</small>
                    <strong>{(rule.support * 100).toFixed(0)}%</strong>
                  </div>
                </div>
              </Card.Body>
            </Card>
          </Col>
        ))}
      </Row>

      {/* Association Rules Table */}
      <Card>
        <Card.Header>
          <FiTrendingUp className="me-2" /> All Association Rules
        </Card.Header>
        <Card.Body className="p-0">
          {rules.length > 0 ? (
            <Table hover responsive className="mb-0">
              <thead>
                <tr>
                  <th>#</th>
                  <th>If Customer Buys</th>
                  <th>Then Recommend</th>
                  <th>Confidence</th>
                  <th>Lift</th>
                  <th>Support</th>
                  <th>Strength</th>
                </tr>
              </thead>
              <tbody>
                {rules.map((rule, index) => (
                  <tr key={index}>
                    <td>{index + 1}</td>
                    <td>
                      {rule.if_items?.map((item, i) => (
                        <Badge key={i} bg="light" text="dark" className="me-1">{item}</Badge>
                      ))}
                    </td>
                    <td>
                      {rule.then_items?.map((item, i) => (
                        <Badge key={i} bg="primary" className="me-1">{item}</Badge>
                      ))}
                    </td>
                    <td>
                      <div className="d-flex align-items-center gap-2">
                        <ProgressBar 
                          now={rule.confidence * 100} 
                          style={{ width: 60, height: 6 }}
                          variant="success"
                        />
                        <span>{(rule.confidence * 100).toFixed(0)}%</span>
                      </div>
                    </td>
                    <td>
                      <span className={rule.lift > 1.5 ? 'text-success fw-bold' : ''}>
                        {rule.lift?.toFixed(2)}
                      </span>
                    </td>
                    <td>{(rule.support * 100).toFixed(1)}%</td>
                    <td>
                      {rule.lift > 2 ? (
                        <Badge bg="success">Strong</Badge>
                      ) : rule.lift > 1.5 ? (
                        <Badge bg="info">Medium</Badge>
                      ) : (
                        <Badge bg="secondary">Weak</Badge>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </Table>
          ) : (
            <div className="text-center py-5 text-muted">
              <FiShoppingCart size={48} className="mb-3" />
              <p>No association rules found. Upload more transaction data to discover patterns.</p>
            </div>
          )}
        </Card.Body>
      </Card>

      {/* Tips Card */}
      <Card className="mt-4 bg-light">
        <Card.Body>
          <h6><FiGift className="me-2" /> How to Use These Insights</h6>
          <Row>
            <Col md={4}>
              <p className="mb-1"><strong>Confidence</strong></p>
              <small className="text-muted">
                Probability that customers who buy item A also buy item B. Higher is better.
              </small>
            </Col>
            <Col md={4}>
              <p className="mb-1"><strong>Lift</strong></p>
              <small className="text-muted">
                How much more likely items are bought together vs. separately. Lift {'>'} 1 means positive association.
              </small>
            </Col>
            <Col md={4}>
              <p className="mb-1"><strong>Support</strong></p>
              <small className="text-muted">
                Percentage of transactions containing both items. Higher support = more common pattern.
              </small>
            </Col>
          </Row>
        </Card.Body>
      </Card>
    </div>
  );
};

export default CrossSelling;
