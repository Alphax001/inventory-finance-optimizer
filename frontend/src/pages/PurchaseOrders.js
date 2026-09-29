import React, { useState, useEffect } from 'react';
import { Row, Col, Card, Table, Badge, Button, Form, Modal } from 'react-bootstrap';
import { FiFileText, FiRefreshCw, FiPrinter, FiDownload, FiCheck, FiPackage } from 'react-icons/fi';
import LoadingSpinner from '../components/LoadingSpinner';
import { getPurchaseOrderSuggestions, getInventory } from '../services/api';

const PurchaseOrders = () => {
  const [loading, setLoading] = useState(true);
  const [suggestions, setSuggestions] = useState([]);
  const [inventory, setInventory] = useState([]);
  const [selectedItems, setSelectedItems] = useState([]);
  const [showModal, setShowModal] = useState(false);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [suggestionsData, inventoryData] = await Promise.all([
        getPurchaseOrderSuggestions(),
        getInventory()
      ]);
      setSuggestions(suggestionsData);
      setInventory(inventoryData);
    } catch (err) {
      console.error('Failed to load data:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSelectItem = (sku) => {
    setSelectedItems(prev => 
      prev.includes(sku) 
        ? prev.filter(s => s !== sku)
        : [...prev, sku]
    );
  };

  const handleSelectAll = () => {
    if (selectedItems.length === suggestions.length) {
      setSelectedItems([]);
    } else {
      setSelectedItems(suggestions.map(s => s.sku));
    }
  };

  const generatePO = () => {
    setShowModal(true);
  };

  const downloadPO = () => {
    // Generate CSV
    const selectedSuggestions = suggestions.filter(s => selectedItems.includes(s.sku));
    const csv = [
      ['SKU', 'Item Name', 'Quantity', 'Unit Price', 'Total', 'Supplier', 'Priority'],
      ...selectedSuggestions.map(s => {
        const qty = Math.round(s.suggested_order_quantity ?? s.suggested_quantity ?? 0);
        const price = s.unit_price ?? (s.estimated_cost && qty ? s.estimated_cost / qty : 0);
        const total = s.estimated_cost ?? (qty * price);
        return [
          s.sku,
          `"${(s.item_name || '').replace(/"/g, '""')}"`,
          qty,
          price.toFixed(2),
          total.toFixed(2),
          s.supplier || 'Default Supplier',
          s.urgency || s.priority || 'medium'
        ];
      })
    ].map(row => row.join(',')).join('\n');

    const blob = new Blob([csv], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `purchase_order_${new Date().toISOString().split('T')[0]}.csv`;
    a.click();
  };

  if (loading) {
    return <LoadingSpinner message="Loading purchase order suggestions..." />;
  }

  const totalValue = selectedItems.reduce((sum, sku) => {
    const item = suggestions.find(s => s.sku === sku);
    if (!item) return sum;
    const qty = item.suggested_order_quantity ?? item.suggested_quantity ?? 0;
    const price = item.unit_price ?? (item.estimated_cost && qty ? item.estimated_cost / qty : 0);
    const itemCost = item.estimated_cost ?? (qty * price);
    return sum + itemCost;
  }, 0);

  return (
    <div>
      {/* Page Header */}
      <div className="page-header d-flex justify-content-between align-items-center">
        <div>
          <h1>Purchase Order Generator</h1>
          <p>Smart reorder suggestions based on demand forecasting</p>
        </div>
        <div className="d-flex gap-2">
          <Button variant="outline-secondary" onClick={fetchData}>
            <FiRefreshCw className="me-2" /> Refresh
          </Button>
          <Button 
            variant="primary" 
            onClick={generatePO}
            disabled={selectedItems.length === 0}
          >
            <FiFileText className="me-2" /> Generate PO ({selectedItems.length})
          </Button>
        </div>
      </div>

      {/* Summary Cards */}
      <Row className="g-4 mb-4">
        <Col md={3}>
          <Card className="h-100">
            <Card.Body className="text-center">
              <h2 className="text-primary mb-1">{suggestions.length}</h2>
              <small className="text-muted">Reorder Suggestions</small>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3}>
          <Card className="h-100">
            <Card.Body className="text-center">
              <h2 className="text-success mb-1">{selectedItems.length}</h2>
              <small className="text-muted">Selected Items</small>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3}>
          <Card className="h-100">
            <Card.Body className="text-center">
              <h2 className="text-info mb-1">${totalValue.toLocaleString()}</h2>
              <small className="text-muted">Est. Order Value</small>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3}>
          <Card className="h-100">
            <Card.Body className="text-center">
              <h2 className="text-warning mb-1">
                {suggestions.filter(s => (s.urgency || s.priority) === 'high' || (s.urgency || s.priority) === 'critical').length}
              </h2>
              <small className="text-muted">High Priority</small>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* Suggestions Table */}
      <Card>
        <Card.Header className="d-flex justify-content-between align-items-center">
          <span><FiPackage className="me-2" /> Reorder Suggestions</span>
          <Form.Check 
            type="checkbox"
            label="Select All"
            checked={selectedItems.length === suggestions.length && suggestions.length > 0}
            onChange={handleSelectAll}
          />
        </Card.Header>
        <Card.Body className="p-0">
          {suggestions.length > 0 ? (
            <Table hover responsive className="mb-0">
              <thead>
                <tr>
                  <th style={{ width: 50 }}>
                    <Form.Check 
                      type="checkbox"
                      checked={selectedItems.length === suggestions.length}
                      onChange={handleSelectAll}
                    />
                  </th>
                  <th>SKU</th>
                  <th>Item Name</th>
                  <th>Current Stock</th>
                  <th>Suggested Qty</th>
                  <th>Unit Price</th>
                  <th>Est. Total</th>
                  <th>Priority</th>
                  <th>Reason</th>
                </tr>
              </thead>
              <tbody>
                {suggestions.map((item, index) => {
                  const qty = Math.round(item.suggested_order_quantity ?? item.suggested_quantity ?? 0);
                  const stock = item.current_quantity ?? item.current_stock ?? 0;
                  const price = item.unit_price ?? (item.estimated_cost && qty ? item.estimated_cost / qty : 0);
                  const total = item.estimated_cost ?? (qty * price);
                  const urgency = item.urgency || item.priority || 'medium';
                  return (
                    <tr key={index} className={selectedItems.includes(item.sku) ? 'table-active' : ''}>
                      <td>
                        <Form.Check 
                          type="checkbox"
                          checked={selectedItems.includes(item.sku)}
                          onChange={() => handleSelectItem(item.sku)}
                        />
                      </td>
                      <td><code>{item.sku}</code></td>
                      <td>{item.item_name}</td>
                      <td>{stock}</td>
                      <td><strong className="text-primary">{qty}</strong></td>
                      <td>${price.toFixed(2)}</td>
                      <td>${total.toFixed(2)}</td>
                      <td>
                        <Badge bg={
                          urgency === 'critical' ? 'danger' :
                          urgency === 'high' ? 'danger' :
                          urgency === 'medium' ? 'warning' : 'info'
                        }>
                          {urgency}
                        </Badge>
                      </td>
                      <td>
                        <small className="text-muted">{item.reason || 'Below reorder point'}</small>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </Table>
          ) : (
            <div className="text-center py-5 text-muted">
              <FiCheck size={48} className="mb-3 text-success" />
              <h5>No Reorder Needed</h5>
              <p>All inventory levels are healthy. No purchase orders required at this time.</p>
            </div>
          )}
        </Card.Body>
      </Card>

      {/* Manual PO Creation */}
      <Card className="mt-4">
        <Card.Header>
          <FiFileText className="me-2" /> Create Manual Purchase Order
        </Card.Header>
        <Card.Body>
          <Row>
            <Col md={4}>
              <Form.Group className="mb-3">
                <Form.Label>Select Product</Form.Label>
                <Form.Select>
                  <option value="">Choose a product...</option>
                  {inventory.map(item => (
                    <option key={item.id} value={item.sku}>
                      {item.sku} - {item.name}
                    </option>
                  ))}
                </Form.Select>
              </Form.Group>
            </Col>
            <Col md={3}>
              <Form.Group className="mb-3">
                <Form.Label>Quantity</Form.Label>
                <Form.Control type="number" placeholder="Enter quantity" min="1" />
              </Form.Group>
            </Col>
            <Col md={3}>
              <Form.Group className="mb-3">
                <Form.Label>Supplier</Form.Label>
                <Form.Select>
                  <option value="">Select supplier...</option>
                  <option value="supplier1">Grocery Supplier Co.</option>
                  <option value="supplier2">Electronics Supplier Co.</option>
                  <option value="supplier3">General Supplier Co.</option>
                </Form.Select>
              </Form.Group>
            </Col>
            <Col md={2} className="d-flex align-items-end">
              <Button variant="outline-primary" className="mb-3 w-100">
                Add to PO
              </Button>
            </Col>
          </Row>
        </Card.Body>
      </Card>

      {/* PO Modal */}
      <Modal show={showModal} onHide={() => setShowModal(false)} size="lg">
        <Modal.Header closeButton>
          <Modal.Title>
            <FiFileText className="me-2" /> Purchase Order Preview
          </Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <div className="mb-4">
            <Row>
              <Col>
                <strong>PO Number:</strong> PO-{new Date().getTime().toString().slice(-8)}
              </Col>
              <Col>
                <strong>Date:</strong> {new Date().toLocaleDateString()}
              </Col>
            </Row>
          </div>
          
          <Table bordered size="sm">
            <thead>
              <tr>
                <th>SKU</th>
                <th>Item</th>
                <th>Qty</th>
                <th>Unit Price</th>
                <th>Total</th>
              </tr>
            </thead>
            <tbody>
              {suggestions
                .filter(s => selectedItems.includes(s.sku))
                .map((item, index) => {
                  const qty = Math.round(item.suggested_order_quantity ?? item.suggested_quantity ?? 0);
                  const price = item.unit_price ?? (item.estimated_cost && qty ? item.estimated_cost / qty : 0);
                  const total = item.estimated_cost ?? (qty * price);
                  return (
                    <tr key={index}>
                      <td>{item.sku}</td>
                      <td>{item.item_name}</td>
                      <td>{qty}</td>
                      <td>${price.toFixed(2)}</td>
                      <td>${total.toFixed(2)}</td>
                    </tr>
                  );
                })}
            </tbody>
            <tfoot>
              <tr>
                <td colSpan="4" className="text-end"><strong>Grand Total:</strong></td>
                <td><strong>${totalValue.toFixed(2)}</strong></td>
              </tr>
            </tfoot>
          </Table>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="outline-secondary" onClick={() => setShowModal(false)}>
            Cancel
          </Button>
          <Button variant="outline-primary">
            <FiPrinter className="me-2" /> Print
          </Button>
          <Button variant="primary" onClick={downloadPO}>
            <FiDownload className="me-2" /> Download CSV
          </Button>
        </Modal.Footer>
      </Modal>
    </div>
  );
};

export default PurchaseOrders;
