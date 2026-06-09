import "./SSButton.css";

export default function SSButton({
  children,
  variant = "solid", // solid, outline, danger 
  icon: Icon,
  onClick,
  type = "button",
  disabled = false,
  className = "",
}) {
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      className={`custom-button custom-button--${variant} ${className}`}
    >
      {Icon && <Icon className="custom-button-icon" />}
      <span>{children}</span>
    </button>
  );
}