-- ============================================================
-- VITA MANAGER - Script de creación de tablas (PostgreSQL)
-- Esquema: vita_manager_bd
-- Ejecutar: CREATE DATABASE vita_manager; luego \i sql/01_crear_tablas.sql
-- ============================================================

CREATE SCHEMA IF NOT EXISTS vita_manager_bd;
SET search_path TO vita_manager_bd;

-- 1) Usuario
CREATE TABLE IF NOT EXISTS vita_manager_bd.usuario (
    id_usuario SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(100) NOT NULL,
    rol VARCHAR(50) NOT NULL,
    nombres VARCHAR(100) NOT NULL,
    apellidos VARCHAR(100) NOT NULL
);

-- 2) Cliente
CREATE TABLE IF NOT EXISTS vita_manager_bd.cliente (
    id_cliente SERIAL PRIMARY KEY,
    cedula VARCHAR(20) UNIQUE NOT NULL,
    nombres VARCHAR(100) NOT NULL,
    apellidos VARCHAR(100) NOT NULL,
    telefono VARCHAR(30),
    direccion VARCHAR(250)
);

-- 3) Producto
CREATE TABLE IF NOT EXISTS vita_manager_bd.producto (
    id_producto SERIAL PRIMARY KEY,
    marca VARCHAR(100) NOT NULL,
    precio DECIMAL(10,2) NOT NULL,
    stock INT NOT NULL DEFAULT 0
);

-- 4) Factura
CREATE TABLE IF NOT EXISTS vita_manager_bd.factura (
    id_factura SERIAL PRIMARY KEY,
    id_cliente INT NOT NULL REFERENCES vita_manager_bd.cliente(id_cliente),
    id_usuario INT NOT NULL REFERENCES vita_manager_bd.usuario(id_usuario),
    codigo VARCHAR(20) UNIQUE,
    fecha TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    total DECIMAL(12,2) NOT NULL,
    estado VARCHAR(20) CHECK (estado IN ('pendiente','pagada','anulada')),
    metodo_pago VARCHAR(50),
    observaciones TEXT,
    comprobante_ruta VARCHAR(500)
);

-- 5) Venta (detalle de factura)
CREATE TABLE IF NOT EXISTS vita_manager_bd.venta (
    id_venta SERIAL PRIMARY KEY,
    id_factura INT NOT NULL REFERENCES vita_manager_bd.factura(id_factura),
    id_producto INT NOT NULL REFERENCES vita_manager_bd.producto(id_producto),
    cantidad INT NOT NULL CHECK (cantidad > 0),
    fecha TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    total DECIMAL(10,2) NOT NULL
);

-- 6) Abono
CREATE TABLE IF NOT EXISTS vita_manager_bd.abono (
    id_abono SERIAL PRIMARY KEY,
    id_factura INT NOT NULL REFERENCES vita_manager_bd.factura(id_factura),
    id_cliente INT NOT NULL REFERENCES vita_manager_bd.cliente(id_cliente),
    id_usuario INT NOT NULL REFERENCES vita_manager_bd.usuario(id_usuario),
    monto DECIMAL(10,2) NOT NULL CHECK (monto > 0),
    fecha TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    codigo_comprobante VARCHAR(20)
);

-- 7) Inventario
CREATE TABLE IF NOT EXISTS vita_manager_bd.inventario (
    id_inventario SERIAL PRIMARY KEY,
    id_producto INT NOT NULL REFERENCES vita_manager_bd.producto(id_producto),
    id_usuario INT NOT NULL REFERENCES vita_manager_bd.usuario(id_usuario),
    fecha_ingreso TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    cantidad INT NOT NULL CHECK (cantidad >= 0),
    proveedor VARCHAR(100),
    ubicacion VARCHAR(100),
    costo_unitario DECIMAL(10,2) NOT NULL,
    tipo_movimiento VARCHAR(20) CHECK (tipo_movimiento IN ('entrada','salida','ajuste'))
);

-- 8) Caja
CREATE TABLE IF NOT EXISTS vita_manager_bd.caja (
    id_caja SERIAL PRIMARY KEY,
    id_usuario INT NOT NULL REFERENCES vita_manager_bd.usuario(id_usuario),
    fecha DATE NOT NULL DEFAULT CURRENT_DATE,
    fecha_cierre TIMESTAMP,
    caja_inicial DECIMAL(10,2) NOT NULL,
    total_ingresos DECIMAL(10,2) DEFAULT 0,
    total_egresos DECIMAL(10,2) DEFAULT 0,
    caja_final DECIMAL(10,2),
    estado VARCHAR(20) CHECK (estado IN ('abierta','cerrada'))
);

-- 9) Movimiento Caja
CREATE TABLE IF NOT EXISTS vita_manager_bd.movimiento_caja (
    id_movimiento SERIAL PRIMARY KEY,
    id_caja INT NOT NULL REFERENCES vita_manager_bd.caja(id_caja),
    id_usuario INT NOT NULL REFERENCES vita_manager_bd.usuario(id_usuario),
    tipo_movimiento VARCHAR(10) CHECK (tipo_movimiento IN ('ingreso','egreso')),
    monto DECIMAL(10,2) NOT NULL CHECK (monto > 0),
    fecha TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    descripcion TEXT
);

-- 10) Auditoría
CREATE TABLE IF NOT EXISTS vita_manager_bd.auditoria (
    id_auditoria SERIAL PRIMARY KEY,
    id_usuario INT NOT NULL REFERENCES vita_manager_bd.usuario(id_usuario),
    fecha TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    detalle TEXT NOT NULL,
    modulo VARCHAR(100) NOT NULL
);
