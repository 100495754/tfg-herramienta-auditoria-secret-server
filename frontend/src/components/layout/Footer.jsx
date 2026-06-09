import './Footer.css';
import { FiHelpCircle, FiShield, FiFileText, FiGlobe, FiChevronDown, FiInfo } from 'react-icons/fi';
import { FiGithub, FiLinkedin, FiMail } from 'react-icons/fi'
export default function Footer() {

  return (
    <footer className="footer-container">
      
      {/* SECCIÓN IZQUIERDA */}
      <div className="footer-left">
        <div className="footer-logo">
          <img src="/public/gmvpng.png" alt="Logo de la empresa" />
        </div>
        <span className="footer-company">GMV Innovating Solutions S.L.</span>
        <span className="footer-divider">|</span>
        <span className="footer-copyright">© 2026 </span>
      </div>

      {/* SECCIÓN CENTRAL */}
      <div className="footer-center">
        <div className="footer-links">
            <a href="https://github.com/TuUsuario" target="_blank" rel="noopener noreferrer" className="footer-link">
                <FiGithub />
                <span>GitHub</span>
            </a>
            <span className="footer-dot">•</span>
            <a href="https://tuportfolio.com" target="_blank" rel="noopener noreferrer" className="footer-link">
                <FiGlobe /> 
                <span>Portfolio</span>
            </a>
            <span className="footer-dot">•</span>

            <a href="https://linkedin.com/in/TuUsuario" target="_blank" rel="noopener noreferrer" className="footer-link">
                <FiLinkedin />
                <span>LinkedIn</span>
            </a>
        </div>
        <div className="firma">
            <span className="firma-texto">Made by   <b className="firma-nombre"> Carlos Moreno González </b></span>
        </div>
      </div>

      {/* SECCIÓN DERECHA */}
      <div className="footer-right">
        <button className="footer-pill-btn">
          <FiGlobe />
          <span>ES</span>
          <FiChevronDown style={{ marginLeft: '4px' }} />
        </button>
        
        <button className="footer-pill-btn">
          <FiInfo />
          <span>Version: beta v1</span>
        </button>

        
      </div>

    </footer>
  );
}