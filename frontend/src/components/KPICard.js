import React from 'react';

const KPICard = ({ title, value, icon, variant = 'primary', subtitle }) => {
  return (
    <div className="kpi-card">
      <div className={`icon-wrapper ${variant}`}>
        {icon}
      </div>
      <h3>{value}</h3>
      <p>{title}</p>
      {subtitle && <small className="text-muted">{subtitle}</small>}
    </div>
  );
};

export default KPICard;
