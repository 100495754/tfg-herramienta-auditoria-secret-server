import React from 'react';
import { FiArrowUpRight } from 'react-icons/fi'; // La flechita de la derecha
import './MainBlock.css';
export default function MainBlock({ titulo, contenido, comparativa, icon: Icon }) {
    return (
        <div className="mainblock-container">
            {/* Fila Superior */}
            <div className="mainblock-header">
                <p className="mainblock-title">{titulo}</p>
                {Icon && <Icon className="mainblock-icon" />}
            </div>

            {/* Fila Inferior */}
            <div className="mainblock-body">
                <p className="mainblock-content">{contenido}</p>
                
                <div className="mainblock-comparativa-wrapper">
                    <p className="mainblock-comparativa">{comparativa}</p>
                </div>
            </div>
        </div>
    );
}