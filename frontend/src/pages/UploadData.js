import React, { useState } from 'react';
import { Row, Col, Card, Button, Alert, ProgressBar } from 'react-bootstrap';
import { FiUpload, FiFile, FiCheck, FiX, FiDatabase } from 'react-icons/fi';
import { uploadSalesCSV, uploadInventoryCSV } from '../services/api';

const UploadData = () => {
  const [uploads, setUploads] = useState({
    sales: { file: null, status: 'idle', message: '' },
    inventory: { file: null, status: 'idle', message: '' },
    transactions: { file: null, status: 'idle', message: '' }
  });

  const handleFileSelect = (type, event) => {
    const file = event.target.files[0];
    if (file) {
      setUploads(prev => ({
        ...prev,
        [type]: { file, status: 'selected', message: '' }
      }));
    }
  };

  const handleUpload = async (type) => {
    const file = uploads[type].file;
    if (!file) return;

    setUploads(prev => ({
      ...prev,
      [type]: { ...prev[type], status: 'uploading', message: '' }
    }));

    try {
      let response;
      if (type === 'sales') {
        response = await uploadSalesCSV(file);
      } else if (type === 'inventory') {
        response = await uploadInventoryCSV(file);
      } else {
        // For transactions, use sales upload endpoint
        response = await uploadSalesCSV(file);
      }

      setUploads(prev => ({
        ...prev,
        [type]: { 
          ...prev[type], 
          status: 'success', 
          message: response.rows_processed !== undefined 
            ? `${response.message || 'Successfully uploaded'} (${response.rows_processed} records)`
            : (response.message || `Successfully uploaded ${response.records_processed || 0} records`)
        }
      }));
    } catch (error) {
      setUploads(prev => ({
        ...prev,
        [type]: { 
          ...prev[type], 
          status: 'error', 
          message: error.response?.data?.detail || 'Upload failed. Please check file format.'
        }
      }));
    }
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    e.currentTarget.classList.add('dragover');
  };

  const handleDragLeave = (e) => {
    e.currentTarget.classList.remove('dragover');
  };

  const handleDrop = (type, e) => {
    e.preventDefault();
    e.currentTarget.classList.remove('dragover');
    const file = e.dataTransfer.files[0];
    if (file && file.name.endsWith('.csv')) {
      setUploads(prev => ({
        ...prev,
        [type]: { file, status: 'selected', message: '' }
      }));
    }
  };

  const UploadCard = ({ type, title, description, acceptedFormat }) => {
    const upload = uploads[type];
    
    return (
      <Card className="h-100">
        <Card.Header>
          <FiDatabase className="me-2" /> {title}
        </Card.Header>
        <Card.Body>
          <p className="text-muted mb-3">{description}</p>
          
          <div 
            className={`upload-zone ${upload.status === 'selected' ? 'border-primary' : ''}`}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={(e) => handleDrop(type, e)}
            onClick={() => document.getElementById(`file-${type}`).click()}
          >
            <input
              type="file"
              id={`file-${type}`}
              accept=".csv"
              onChange={(e) => handleFileSelect(type, e)}
              style={{ display: 'none' }}
            />
            
            {upload.file ? (
              <div>
                <FiFile size={48} className="text-primary mb-3" />
                <h5>{upload.file.name}</h5>
                <small className="text-muted">
                  {(upload.file.size / 1024).toFixed(1)} KB
                </small>
              </div>
            ) : (
              <div>
                <FiUpload size={48} />
                <h5 className="mt-3">Drag & Drop or Click to Upload</h5>
                <small className="text-muted">{acceptedFormat}</small>
              </div>
            )}
          </div>

          {upload.status === 'uploading' && (
            <div className="mt-3">
              <ProgressBar animated now={100} label="Uploading..." />
            </div>
          )}

          {upload.status === 'success' && (
            <Alert variant="success" className="mt-3 mb-0">
              <FiCheck className="me-2" /> {upload.message}
            </Alert>
          )}

          {upload.status === 'error' && (
            <Alert variant="danger" className="mt-3 mb-0">
              <FiX className="me-2" /> {upload.message}
            </Alert>
          )}

          <div className="mt-3 d-flex gap-2">
            <Button 
              variant="primary" 
              disabled={!upload.file || upload.status === 'uploading'}
              onClick={() => handleUpload(type)}
            >
              <FiUpload className="me-2" /> Upload File
            </Button>
            {upload.file && (
              <Button 
                variant="outline-secondary"
                onClick={() => setUploads(prev => ({
                  ...prev,
                  [type]: { file: null, status: 'idle', message: '' }
                }))}
              >
                Clear
              </Button>
            )}
          </div>
        </Card.Body>
      </Card>
    );
  };

  return (
    <div>
      {/* Page Header */}
      <div className="page-header">
        <h1>Upload Data</h1>
        <p>Import your sales, inventory, and transaction data for analysis</p>
      </div>

      {/* Info Alert */}
      <Alert variant="info" className="mb-4">
        <strong>💡 Tip:</strong> Upload CSV files with the correct column headers. 
        Sales data should include: <code>date, sku, quantity</code>. 
        Inventory data should include: <code>sku, product_name, stock, expiry_date</code>.
      </Alert>

      {/* Upload Cards */}
      <Row className="g-4">
        <Col md={6} lg={4}>
          <UploadCard
            type="sales"
            title="Sales Data"
            description="Upload historical sales records for demand forecasting and trend analysis."
            acceptedFormat="CSV with: date, sku, quantity, price"
          />
        </Col>
        <Col md={6} lg={4}>
          <UploadCard
            type="inventory"
            title="Inventory Data"
            description="Upload current inventory status including stock levels and expiry dates."
            acceptedFormat="CSV with: sku, product_name, stock, expiry_date"
          />
        </Col>
        <Col md={6} lg={4}>
          <UploadCard
            type="transactions"
            title="Transaction Data"
            description="Upload transaction baskets for cross-selling analysis."
            acceptedFormat="CSV with: transaction_id, date, sku, quantity"
          />
        </Col>
      </Row>

      {/* Format Guide */}
      <Card className="mt-4">
        <Card.Header>
          <FiFile className="me-2" /> CSV Format Guide
        </Card.Header>
        <Card.Body>
          <Row>
            <Col md={4}>
              <h6>Sales CSV Example</h6>
              <pre className="bg-light p-3 rounded">
{`date,sku,quantity,price
2024-01-01,SKU001,12,29.99
2024-01-02,SKU001,10,29.99
2024-01-03,SKU002,8,19.99`}
              </pre>
            </Col>
            <Col md={4}>
              <h6>Inventory CSV Example</h6>
              <pre className="bg-light p-3 rounded">
{`sku,product_name,stock,expiry_date
SKU001,Product A,50,2024-10-10
SKU002,Product B,30,2024-09-20
SKU003,Product C,100,2024-12-15`}
              </pre>
            </Col>
            <Col md={4}>
              <h6>Transaction CSV Example</h6>
              <pre className="bg-light p-3 rounded">
{`transaction_id,date,sku,quantity
TXN001,2024-01-01,SKU001,2
TXN001,2024-01-01,SKU002,1
TXN002,2024-01-02,SKU001,1`}
              </pre>
            </Col>
          </Row>
        </Card.Body>
      </Card>
    </div>
  );
};

export default UploadData;
