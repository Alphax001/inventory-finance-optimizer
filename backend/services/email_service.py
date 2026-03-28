"""
Email Notification Service for Inventory Alerts

This service handles sending professional HTML email notifications for:
- Near expiry stock alerts
- Low stock / reorder alerts
- Critical inventory warnings
"""

import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Dict, Optional
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()


class EmailConfig:
    """Email configuration from environment variables"""
    SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USERNAME: str = os.getenv("SMTP_USERNAME", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
    FROM_EMAIL: str = os.getenv("FROM_EMAIL", "")
    FROM_NAME: str = os.getenv("FROM_NAME", "Inventory Alert System")
    EMAIL_ENABLED: bool = os.getenv("EMAIL_ENABLED", "false").lower() == "true"


def get_email_template_header(title: str) -> str:
    """Generate the HTML email header with styling"""
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{title}</title>
        <style>
            * {{
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }}
            body {{
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background-color: #f5f7fa;
                line-height: 1.6;
            }}
            .email-container {{
                max-width: 700px;
                margin: 0 auto;
                background-color: #ffffff;
                border-radius: 12px;
                overflow: hidden;
                box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
            }}
            .header {{
                background: linear-gradient(135deg, #2c3e50 0%, #3498db 100%);
                padding: 35px 30px;
                text-align: center;
            }}
            .header h1 {{
                color: #ffffff;
                font-size: 28px;
                font-weight: 600;
                margin-bottom: 8px;
            }}
            .header .subtitle {{
                color: rgba(255, 255, 255, 0.85);
                font-size: 14px;
            }}
            .logo {{
                width: 60px;
                height: 60px;
                background-color: #ffffff;
                border-radius: 50%;
                margin: 0 auto 15px;
                display: flex;
                align-items: center;
                justify-content: center;
                font-size: 30px;
            }}
            .content {{
                padding: 30px;
            }}
            .summary-box {{
                background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
                border-radius: 10px;
                padding: 25px;
                margin-bottom: 25px;
                border-left: 4px solid #3498db;
            }}
            .summary-box h2 {{
                color: #2c3e50;
                font-size: 18px;
                margin-bottom: 15px;
            }}
            .stats-grid {{
                display: flex;
                gap: 15px;
                flex-wrap: wrap;
            }}
            .stat-item {{
                flex: 1;
                min-width: 120px;
                text-align: center;
                padding: 15px;
                background: #ffffff;
                border-radius: 8px;
                box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
            }}
            .stat-value {{
                font-size: 28px;
                font-weight: 700;
                margin-bottom: 5px;
            }}
            .stat-label {{
                font-size: 12px;
                color: #6c757d;
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }}
            .critical {{ color: #dc3545; }}
            .high {{ color: #fd7e14; }}
            .medium {{ color: #ffc107; }}
            .low {{ color: #28a745; }}
            .alert-section {{
                margin-bottom: 30px;
            }}
            .section-title {{
                font-size: 16px;
                font-weight: 600;
                color: #2c3e50;
                margin-bottom: 15px;
                padding-bottom: 10px;
                border-bottom: 2px solid #e9ecef;
                display: flex;
                align-items: center;
                gap: 10px;
            }}
            .alert-card {{
                background: #ffffff;
                border-radius: 10px;
                padding: 20px;
                margin-bottom: 15px;
                border: 1px solid #e9ecef;
                transition: transform 0.2s, box-shadow 0.2s;
            }}
            .alert-card:hover {{
                transform: translateY(-2px);
                box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
            }}
            .alert-card.critical {{
                border-left: 4px solid #dc3545;
                background: linear-gradient(to right, #fff5f5 0%, #ffffff 100%);
            }}
            .alert-card.high {{
                border-left: 4px solid #fd7e14;
                background: linear-gradient(to right, #fff8f0 0%, #ffffff 100%);
            }}
            .alert-card.medium {{
                border-left: 4px solid #ffc107;
                background: linear-gradient(to right, #fffdf0 0%, #ffffff 100%);
            }}
            .alert-card.low {{
                border-left: 4px solid #28a745;
                background: linear-gradient(to right, #f0fff4 0%, #ffffff 100%);
            }}
            .alert-header {{
                display: flex;
                justify-content: space-between;
                align-items: flex-start;
                margin-bottom: 12px;
            }}
            .alert-title {{
                font-weight: 600;
                color: #2c3e50;
                font-size: 16px;
            }}
            .alert-sku {{
                font-size: 12px;
                color: #6c757d;
                background: #f1f3f5;
                padding: 3px 10px;
                border-radius: 15px;
            }}
            .severity-badge {{
                display: inline-block;
                padding: 4px 12px;
                border-radius: 20px;
                font-size: 11px;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }}
            .severity-badge.critical {{
                background: #dc3545;
                color: #ffffff;
            }}
            .severity-badge.high {{
                background: #fd7e14;
                color: #ffffff;
            }}
            .severity-badge.medium {{
                background: #ffc107;
                color: #212529;
            }}
            .severity-badge.low {{
                background: #28a745;
                color: #ffffff;
            }}
            .alert-message {{
                color: #495057;
                margin-bottom: 12px;
                font-size: 14px;
            }}
            .alert-details {{
                display: flex;
                gap: 20px;
                font-size: 13px;
                color: #6c757d;
                flex-wrap: wrap;
            }}
            .detail-item {{
                display: flex;
                align-items: center;
                gap: 5px;
            }}
            .action-box {{
                background: #e7f5ff;
                border-radius: 6px;
                padding: 12px 15px;
                margin-top: 12px;
                font-size: 13px;
                color: #1971c2;
            }}
            .action-box strong {{
                color: #1864ab;
            }}
            .table-container {{
                overflow-x: auto;
                margin: 20px 0;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
                font-size: 14px;
            }}
            th {{
                background: #2c3e50;
                color: #ffffff;
                padding: 14px 15px;
                text-align: left;
                font-weight: 600;
                font-size: 12px;
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }}
            th:first-child {{
                border-radius: 8px 0 0 0;
            }}
            th:last-child {{
                border-radius: 0 8px 0 0;
            }}
            td {{
                padding: 14px 15px;
                border-bottom: 1px solid #e9ecef;
            }}
            tr:nth-child(even) {{
                background-color: #f8f9fa;
            }}
            tr:hover {{
                background-color: #e7f5ff;
            }}
            .footer {{
                background: #2c3e50;
                padding: 25px 30px;
                text-align: center;
                color: rgba(255, 255, 255, 0.8);
                font-size: 13px;
            }}
            .footer a {{
                color: #3498db;
                text-decoration: none;
            }}
            .cta-button {{
                display: inline-block;
                background: linear-gradient(135deg, #3498db 0%, #2980b9 100%);
                color: #ffffff;
                padding: 14px 30px;
                border-radius: 8px;
                text-decoration: none;
                font-weight: 600;
                font-size: 14px;
                margin: 20px 0;
                box-shadow: 0 4px 15px rgba(52, 152, 219, 0.4);
            }}
            .divider {{
                height: 1px;
                background: linear-gradient(to right, transparent, #e9ecef, transparent);
                margin: 25px 0;
            }}
            @media (max-width: 600px) {{
                .stats-grid {{
                    flex-direction: column;
                }}
                .stat-item {{
                    min-width: 100%;
                }}
                .alert-header {{
                    flex-direction: column;
                    gap: 10px;
                }}
                .alert-details {{
                    flex-direction: column;
                    gap: 8px;
                }}
            }}
        </style>
    </head>
    <body>
        <div class="email-container">
            <div class="header">
                <div class="logo">📦</div>
                <h1>{title}</h1>
                <p class="subtitle">Automated Inventory Alert Notification</p>
            </div>
            <div class="content">
    """


def get_email_template_footer() -> str:
    """Generate the HTML email footer"""
    current_time = datetime.now().strftime("%B %d, %Y at %I:%M %p")
    return f"""
            </div>
            <div class="footer">
                <p>This is an automated notification from your Inventory Management System</p>
                <p style="margin-top: 10px;">Generated on {current_time}</p>
                <p style="margin-top: 15px; font-size: 11px; opacity: 0.7;">
                    To manage your notification preferences, please visit the Settings page in your dashboard.
                </p>
            </div>
        </div>
    </body>
    </html>
    """


def generate_alert_summary_html(alerts: List[Dict]) -> str:
    """Generate summary statistics HTML"""
    critical_count = sum(1 for a in alerts if a.get('severity') == 'critical')
    high_count = sum(1 for a in alerts if a.get('severity') == 'high')
    medium_count = sum(1 for a in alerts if a.get('severity') == 'medium')
    low_count = sum(1 for a in alerts if a.get('severity') == 'low')
    
    return f"""
    <div class="summary-box">
        <h2>📊 Alert Summary</h2>
        <div class="stats-grid">
            <div class="stat-item">
                <div class="stat-value critical">{critical_count}</div>
                <div class="stat-label">Critical</div>
            </div>
            <div class="stat-item">
                <div class="stat-value high">{high_count}</div>
                <div class="stat-label">High</div>
            </div>
            <div class="stat-item">
                <div class="stat-value medium">{medium_count}</div>
                <div class="stat-label">Medium</div>
            </div>
            <div class="stat-item">
                <div class="stat-value low">{low_count}</div>
                <div class="stat-label">Low</div>
            </div>
        </div>
    </div>
    """


def generate_expiry_alerts_html(expiry_alerts: List[Dict]) -> str:
    """Generate HTML for expiry risk alerts"""
    if not expiry_alerts:
        return ""
    
    html = """
    <div class="alert-section">
        <h3 class="section-title">⏰ Near Expiry Stock Alerts</h3>
    """
    
    for alert in expiry_alerts:
        severity = alert.get('severity', 'medium')
        html += f"""
        <div class="alert-card {severity}">
            <div class="alert-header">
                <div>
                    <span class="alert-title">{alert.get('item_name', 'Unknown Item')}</span>
                    <span class="alert-sku">SKU: {alert.get('sku', 'N/A')}</span>
                </div>
                <span class="severity-badge {severity}">{severity}</span>
            </div>
            <p class="alert-message">{alert.get('message', '')}</p>
            <div class="alert-details">
                <span class="detail-item">📦 Current Stock: <strong>{alert.get('current_quantity', 0)}</strong> units</span>
                <span class="detail-item">📅 Days to Expiry: <strong>{alert.get('days_to_expiry', 'N/A')}</strong></span>
            </div>
            <div class="action-box">
                <strong>Recommended Action:</strong> {alert.get('recommended_action', 'Review inventory')}
            </div>
        </div>
        """
    
    html += "</div>"
    return html


def generate_reorder_alerts_html(reorder_alerts: List[Dict]) -> str:
    """Generate HTML for reorder/low stock alerts"""
    if not reorder_alerts:
        return ""
    
    html = """
    <div class="alert-section">
        <h3 class="section-title">🔄 Reorder Stock Alerts</h3>
    """
    
    for alert in reorder_alerts:
        severity = alert.get('severity', 'medium')
        html += f"""
        <div class="alert-card {severity}">
            <div class="alert-header">
                <div>
                    <span class="alert-title">{alert.get('item_name', 'Unknown Item')}</span>
                    <span class="alert-sku">SKU: {alert.get('sku', 'N/A')}</span>
                </div>
                <span class="severity-badge {severity}">{severity}</span>
            </div>
            <p class="alert-message">{alert.get('message', '')}</p>
            <div class="alert-details">
                <span class="detail-item">📦 Current Stock: <strong>{alert.get('current_quantity', 0)}</strong> units</span>
                <span class="detail-item">📉 Reorder Level: <strong>{alert.get('reorder_level', 'N/A')}</strong></span>
            </div>
            <div class="action-box">
                <strong>Recommended Action:</strong> {alert.get('recommended_action', 'Review inventory')}
            </div>
        </div>
        """
    
    html += "</div>"
    return html


def generate_alerts_table_html(alerts: List[Dict], title: str = "All Alerts") -> str:
    """Generate an HTML table for all alerts"""
    if not alerts:
        return ""
    
    html = f"""
    <div class="alert-section">
        <h3 class="section-title">📋 {title}</h3>
        <div class="table-container">
            <table>
                <thead>
                    <tr>
                        <th>Product</th>
                        <th>SKU</th>
                        <th>Alert Type</th>
                        <th>Severity</th>
                        <th>Stock Qty</th>
                        <th>Action Required</th>
                    </tr>
                </thead>
                <tbody>
    """
    
    for alert in alerts:
        severity = alert.get('severity', 'medium')
        alert_type = alert.get('alert_type', '').replace('_', ' ').title()
        html += f"""
                    <tr>
                        <td><strong>{alert.get('item_name', 'Unknown')}</strong></td>
                        <td>{alert.get('sku', 'N/A')}</td>
                        <td>{alert_type}</td>
                        <td><span class="severity-badge {severity}">{severity}</span></td>
                        <td>{alert.get('current_quantity', 0)}</td>
                        <td>{alert.get('recommended_action', 'Review')}</td>
                    </tr>
        """
    
    html += """
                </tbody>
            </table>
        </div>
    </div>
    """
    return html


def create_inventory_alert_email(
    alerts: List[Dict],
    recipient_email: str,
    include_table: bool = True
) -> Dict:
    """
    Create a complete inventory alert email with professional HTML layout
    
    Args:
        alerts: List of alert dictionaries
        recipient_email: Email address to send to
        include_table: Whether to include a summary table
    
    Returns:
        Dictionary with 'subject', 'html_body', 'text_body'
    """
    # Separate alerts by type
    expiry_alerts = [a for a in alerts if a.get('alert_type') == 'expiry_risk']
    reorder_alerts = [a for a in alerts if a.get('alert_type') in ['low_stock', 'near_reorder', 'out_of_stock']]
    other_alerts = [a for a in alerts if a.get('alert_type') not in ['expiry_risk', 'low_stock', 'near_reorder', 'out_of_stock']]
    
    # Count critical/high alerts for subject line
    critical_count = sum(1 for a in alerts if a.get('severity') in ['critical', 'high'])
    
    # Generate subject
    if critical_count > 0:
        subject = f"🚨 URGENT: {critical_count} Critical Inventory Alert(s) Require Attention"
    else:
        subject = f"📦 Inventory Alert Report - {len(alerts)} Item(s) Need Review"
    
    # Build HTML body
    html_body = get_email_template_header("Inventory Alert Report")
    html_body += generate_alert_summary_html(alerts)
    
    if expiry_alerts:
        html_body += generate_expiry_alerts_html(expiry_alerts)
    
    if reorder_alerts:
        html_body += generate_reorder_alerts_html(reorder_alerts)
    
    if other_alerts:
        html_body += generate_alerts_table_html(other_alerts, "Other Alerts")
    
    if include_table and len(alerts) > 3:
        html_body += '<div class="divider"></div>'
        html_body += generate_alerts_table_html(alerts, "Complete Alert Summary")
    
    html_body += get_email_template_footer()
    
    # Generate plain text version
    text_body = generate_plain_text_email(alerts)
    
    return {
        'subject': subject,
        'html_body': html_body,
        'text_body': text_body,
        'recipient': recipient_email
    }


def generate_plain_text_email(alerts: List[Dict]) -> str:
    """Generate a plain text version of the alert email"""
    lines = [
        "=" * 60,
        "INVENTORY ALERT REPORT",
        "=" * 60,
        f"Generated: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}",
        "",
        "SUMMARY:",
        f"- Total Alerts: {len(alerts)}",
        f"- Critical: {sum(1 for a in alerts if a.get('severity') == 'critical')}",
        f"- High: {sum(1 for a in alerts if a.get('severity') == 'high')}",
        f"- Medium: {sum(1 for a in alerts if a.get('severity') == 'medium')}",
        f"- Low: {sum(1 for a in alerts if a.get('severity') == 'low')}",
        "",
        "-" * 60,
        "ALERT DETAILS:",
        "-" * 60,
    ]
    
    for i, alert in enumerate(alerts, 1):
        lines.extend([
            f"",
            f"Alert #{i}: {alert.get('item_name', 'Unknown')}",
            f"  SKU: {alert.get('sku', 'N/A')}",
            f"  Type: {alert.get('alert_type', '').replace('_', ' ').title()}",
            f"  Severity: {alert.get('severity', 'medium').upper()}",
            f"  Current Stock: {alert.get('current_quantity', 0)} units",
            f"  Message: {alert.get('message', '')}",
            f"  Action: {alert.get('recommended_action', 'Review inventory')}",
        ])
    
    lines.extend([
        "",
        "=" * 60,
        "This is an automated message from your Inventory Management System.",
        "Please do not reply to this email.",
        "=" * 60,
    ])
    
    return "\n".join(lines)


async def send_email(
    to_email: str,
    subject: str,
    html_body: str,
    text_body: str,
    config: Optional[EmailConfig] = None
) -> Dict:
    """
    Send an email using SMTP
    
    Args:
        to_email: Recipient email address
        subject: Email subject
        html_body: HTML content
        text_body: Plain text content
        config: Optional email configuration (uses environment if not provided)
    
    Returns:
        Dictionary with 'success' boolean and 'message'
    """
    if config is None:
        config = EmailConfig()
    
    if not config.EMAIL_ENABLED:
        return {
            'success': False,
            'message': 'Email notifications are disabled. Enable EMAIL_ENABLED in environment.'
        }
    
    if not config.SMTP_USERNAME or not config.SMTP_PASSWORD:
        return {
            'success': False,
            'message': 'SMTP credentials not configured. Set SMTP_USERNAME and SMTP_PASSWORD.'
        }
    
    if not config.FROM_EMAIL:
        return {
            'success': False,
            'message': 'FROM_EMAIL not configured in environment.'
        }
    
    try:
        # Create message
        message = MIMEMultipart("alternative")
        message["Subject"] = subject
        message["From"] = f"{config.FROM_NAME} <{config.FROM_EMAIL}>"
        message["To"] = to_email
        
        # Attach both plain text and HTML versions
        part1 = MIMEText(text_body, "plain")
        part2 = MIMEText(html_body, "html")
        
        message.attach(part1)
        message.attach(part2)
        
        # Send email
        context = ssl.create_default_context()
        
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT) as server:
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
            server.login(config.SMTP_USERNAME, config.SMTP_PASSWORD)
            server.sendmail(config.FROM_EMAIL, to_email, message.as_string())
        
        return {
            'success': True,
            'message': f'Email sent successfully to {to_email}'
        }
    
    except smtplib.SMTPAuthenticationError:
        return {
            'success': False,
            'message': 'SMTP authentication failed. Check your username and password.'
        }
    except smtplib.SMTPException as e:
        return {
            'success': False,
            'message': f'SMTP error: {str(e)}'
        }
    except Exception as e:
        return {
            'success': False,
            'message': f'Failed to send email: {str(e)}'
        }


async def send_inventory_alerts_email(
    alerts: List[Dict],
    recipient_email: str,
    config: Optional[EmailConfig] = None
) -> Dict:
    """
    High-level function to send inventory alert email
    
    Args:
        alerts: List of alert dictionaries
        recipient_email: Email address to send to
        config: Optional email configuration
    
    Returns:
        Dictionary with 'success' boolean and 'message'
    """
    if not alerts:
        return {
            'success': False,
            'message': 'No alerts to send'
        }
    
    if not recipient_email:
        return {
            'success': False,
            'message': 'No recipient email address provided'
        }
    
    # Create email content
    email_content = create_inventory_alert_email(alerts, recipient_email)
    
    # Send the email
    result = await send_email(
        to_email=recipient_email,
        subject=email_content['subject'],
        html_body=email_content['html_body'],
        text_body=email_content['text_body'],
        config=config
    )
    
    return result


def get_email_preview_html(alerts: List[Dict]) -> str:
    """
    Generate HTML preview of the email without sending
    Useful for frontend preview functionality
    
    Args:
        alerts: List of alert dictionaries
    
    Returns:
        Complete HTML string
    """
    email_content = create_inventory_alert_email(alerts, "preview@example.com")
    return email_content['html_body']


# Email configuration model for API
class EmailSettings:
    """Runtime email settings that can be updated via API"""
    def __init__(self):
        self.smtp_host: str = EmailConfig.SMTP_HOST
        self.smtp_port: int = EmailConfig.SMTP_PORT
        self.smtp_username: str = EmailConfig.SMTP_USERNAME
        self.smtp_password: str = EmailConfig.SMTP_PASSWORD
        self.from_email: str = EmailConfig.FROM_EMAIL
        self.from_name: str = EmailConfig.FROM_NAME
        self.enabled: bool = EmailConfig.EMAIL_ENABLED
    
    def to_config(self) -> EmailConfig:
        """Convert to EmailConfig for sending"""
        config = EmailConfig()
        config.SMTP_HOST = self.smtp_host
        config.SMTP_PORT = self.smtp_port
        config.SMTP_USERNAME = self.smtp_username
        config.SMTP_PASSWORD = self.smtp_password
        config.FROM_EMAIL = self.from_email
        config.FROM_NAME = self.from_name
        config.EMAIL_ENABLED = self.enabled
        return config


# Global runtime settings instance
runtime_email_settings = EmailSettings()
