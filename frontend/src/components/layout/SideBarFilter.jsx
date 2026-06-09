import { FiChevronUp, FiChevronDown, FiSquare, FiCheckSquare } from "react-icons/fi";
import './SideBarFilter.css'


const FilterItem = ({ label, count, checked, onToggle }) => (
  <div style={{
    display: 'flex', alignItems: 'center', justifyContent: 'space-between',
    padding: '12px 0', borderBottom: '1px solid #2d2d30', cursor: 'pointer'
  }} onClick={onToggle}>
    <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
      {checked ? <FiCheckSquare color="#fff" /> : <FiSquare color="#fff" />}
      <span style={{ color: '#fff', fontWeight: 600, fontSize: '14px' }}>{label}</span>
    </div>
    <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
      <span style={{
        background: '#22c55e', color: '#fff', fontSize: '12px', fontWeight: 800,
        padding: '2px 10px', borderRadius: '999px', minWidth: '40px', textAlign: 'center'
      }}>{count}</span>
      <FiChevronUp color="#a1a1aa" size={14} />
    </div>
  </div>
);

export default function SidebarFilter({ title, items, onFilterChange }) {
  return (
    <div className="logs-filter">
      <h3 style={{ color: '#e4e4e7', fontSize: '16px', fontWeight: 700, marginBottom: '15px' }}>
        {title}
      </h3>
      {items.map((item, idx) => (
        <FilterItem 
          key={idx} 
          {...item} 
          onToggle={() => onFilterChange(item.label)} 
        />
      ))}
    </div>
  );
}