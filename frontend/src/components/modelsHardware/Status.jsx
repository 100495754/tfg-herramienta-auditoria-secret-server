import './Status.css';

export default function Status(props) {
  const {
    icon,
    label,
    value,
    type = 'progress',
    color,
    max = 100,
    suffix = '',
    text = '',
  } = props;

  const Icon = icon;

  if (type === 'progress') {
    const percentage = (value / max) * 100;

    return (
      <div className="status-metric status-metric--progress">
        <Icon className="status-metric__icon" />
        <span className="status-metric__label">{label}:</span>
        <span className="status-metric__value">
          {value}{suffix}
        </span>
        <div className="status-metric__progress-bar-container">
          <div
            className="status-metric__progress-bar-fill"
            style={{ width: `${percentage}%`, backgroundColor: color }}
          ></div>
        </div>
      </div>
    );
  }

  if (type === 'count') {
    return (
      <div className="status-metric status-metric--count">
        <Icon className="status-metric__icon" />
        <span className="status-metric__label">{label}:</span>
        <span className="status-metric__count-badge">{value}</span>
      </div>
    );
  }

  if (type === 'status') {
    return (
      <div className="status-metric status-metric--status">
        <Icon className="status-metric__icon" style={{ color }} />
        <span className="status-metric__label">{label}:</span>
        <span className="status-metric__count-badge" style={{ backgroundColor: color }}>
          {text}
        </span>
      </div>
    );
  }

  if (type === 'text') {
    return (
      <div className="status-metric status-metric--text">
        <Icon className="status-metric__icon" />
        <span className="status-metric__label">{label}:</span>
        <span className="status-metric__value">{value}</span>
      </div>
    );
  }

  return null;
}
