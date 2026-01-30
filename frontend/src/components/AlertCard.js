import React from 'react';
import { FiAlertCircle, FiAlertTriangle, FiInfo } from 'react-icons/fi';

const AlertCard = ({ alert }) => {
  const getAlertClass = (severity) => {
    switch (severity) {
      case 'critical':
      case 'high':
        return 'critical';
      case 'medium':
        return 'warning';
      default:
        return 'info';
    }
  };

  const getAlertIcon = (severity) => {
    switch (severity) {
      case 'critical':
      case 'high':
        return <FiAlertCircle className="text-danger" />;
      case 'medium':
        return <FiAlertTriangle className="text-warning" />;
      default:
        return <FiInfo className="text-info" />;
    }
  };

  return (
    <div className={`alert-card ${getAlertClass(alert.severity)}`}>
      <div className="d-flex align-items-start gap-3">
        <div className="fs-4">{getAlertIcon(alert.severity)}</div>
        <div className="flex-grow-1">
          <div className="d-flex justify-content-between align-items-start">
            <div>
              <h6 className="mb-1">{alert.item_name || alert.sku}</h6>
              <p className="mb-1 text-muted small">{alert.message}</p>
            </div>
            <span className={`badge badge-${alert.severity}`}>
              {alert.alert_type?.replace('_', ' ').toUpperCase()}
            </span>
          </div>
          {alert.recommended_action && (
            <div className="mt-2">
              <small className="text-primary">
                <strong>Action:</strong> {alert.recommended_action}
              </small>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default AlertCard;
