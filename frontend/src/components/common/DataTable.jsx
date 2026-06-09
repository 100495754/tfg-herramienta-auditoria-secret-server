import React from 'react';
import './DataTable.css';

export default function DataTable({ titulo, columns, data }) {
  return (
    <div className="datatable-container">
      {titulo && <h3 className="datatable-title">{titulo}</h3>}
      
      <div className="table-responsive">
        <table className="custom-table">
          {/* CABECERA */}
          <thead>
            <tr>
              {columns.map((col, index) => (
                <th key={index} style={{ textAlign: col.align || 'left' }}>
                  {col.header}
                </th>
              ))}
            </tr>
          </thead>
          
          {/* CUERPO (FILAS) */}
          <tbody>
            {data.map((fila, rowIndex) => (
              <tr key={rowIndex}>
                {columns.map((col, colIndex) => (
                  <td key={colIndex} style={{ textAlign: col.align || 'left' }}>
                    {col.render ? col.render(fila) : fila[col.key]}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}