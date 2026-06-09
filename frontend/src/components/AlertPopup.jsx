import "./AlertPopup.css";
import { FiX, FiExternalLink, FiClock, FiUser } from "react-icons/fi";
import { MdOutlinePolicy } from "react-icons/md";

export default function AlertPopup({ isOpen, onClose, alertData, onViewDetails }) {
  if (!isOpen || !alertData) return null;

  function handleViewDetails() {
    onClose();
    if (onViewDetails) onViewDetails(alertData);
  }

  return (
    <div className="alert-popup-overlay" onClick={onClose}>
      <div
        className="alert-popup"
        onClick={(e) => e.stopPropagation()}
      >
        <button className="alert-popup__close" onClick={onClose}>
          <FiX />
        </button>

        <div className="alert-popup__risk">
          RISK SCORE: {alertData.riskScore}
        </div>

        <div className="alert-popup__icon-wrap">
          <div className="alert-popup__icon-circle">
            <span>!</span>
          </div>
        </div>

        <h2 className="alert-popup__title">{alertData.title}</h2>

        <p className="alert-popup__description">
          {alertData.description}
        </p>

        <div className="alert-popup__info-card">
          <div className="alert-popup__info-item">
            <div className="alert-popup__info-label">
              <MdOutlinePolicy className="alert-popup__info-icon" />
              <span>TIPO</span>
            </div>
            <div className="alert-popup__info-value">{alertData.type}</div>
          </div>

          <div className="alert-popup__info-item">
            <div className="alert-popup__info-label">
              <FiClock className="alert-popup__info-icon" />
              <span>HORA</span>
            </div>
            <div className="alert-popup__info-value">{alertData.time}</div>
          </div>

          <div className="alert-popup__info-item">
            <div className="alert-popup__info-label">
              <FiUser className="alert-popup__info-icon" />
              <span>ACTOR</span>
            </div>
            <div className="alert-popup__info-value">{alertData.actor}</div>
          </div>
        </div>

        <div className="alert-popup__actions">
          <button className="alert-popup__btn alert-popup__btn--primary" onClick={handleViewDetails}>
            <FiExternalLink />
            <span>View Details</span>
          </button>

          <button
            className="alert-popup__btn alert-popup__btn--secondary"
            onClick={onClose}
          >
            Acknowledge
          </button>
        </div>
      </div>
    </div>
  );
}