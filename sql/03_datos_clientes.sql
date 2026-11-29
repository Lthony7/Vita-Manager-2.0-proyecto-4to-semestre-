-- 30 Clientes
-- Ejecutar después de 01_crear_tablas.sql

SET search_path TO vita_manager_bd;

INSERT INTO vita_manager_bd.cliente (cedula, nombres, apellidos, telefono, direccion) VALUES
('0101010101','Juan','Pérez','0991111111','Av. Quito 123'),
('0202020202','María','Gómez','0992222222','Calle Loja 456'),
('0303030303','Luis','Andrade','0993333333','Av. América 44'),
('0404040404','Ana','Torres','0994444444','Calle 10 de Agosto 789'),
('0505050505','Pedro','Molina','0995555555','Av. Amazonas 234'),
('0606060606','Rosa','Bermeo','0996666666','Calle Guayas 32'),
('0707070707','Marco','Aguilar','0997777777','Av. Portete 789'),
('0808080808','Sofía','Rivas','0998888888','Av. Colón 93'),
('0909090909','Carlos','Mendoza','0999999999','Av. América 100'),
('1010101010','Laura','Torres','0981111111','Av. Quito Norte'),
('1111111111','Roberto','Vega','0982222222','Av. Guayaquil Sur'),
('1212121212','Samuel','Espinel','0983333333','Av. Quito Centro'),
('1313131313','Luis','Reyes','0984444444','Av. Loja 200'),
('1414141414','Andrea','Martínez','0985555555','Av. Cuenca 300'),
('1515151515','Pedro','Gómez','0986666666','Av. Quito Este'),
('1616161616','Marta','Salazar','0987777777','Av. Guayaquil Oeste'),
('1717171717','José','Ramírez','0988888888','Av. Quito Sur'),
('1818181818','Lucía','Fernández','0989999999','Av. Loja Norte'),
('1919191919','Diego','Castro','0971111111','Av. Quito Oeste'),
('2020202020','Paola','Jiménez','0972222222','Av. Guayaquil Centro'),
('2121212121','Esteban','Morales','0973333333','Av. Quito Norte'),
('2222222222','Gabriela','Paredes','0974444444','Av. Loja Sur'),
('2323232323','Fernando','Vera','0975555555','Av. Quito Este'),
('2424242424','Patricia','Cruz','0976666666','Av. Guayaquil Norte'),
('2525252525','Ricardo','Suárez','0977777777','Av. Quito Centro'),
('2626262626','Carolina','Navarro','0978888888','Av. Loja Centro'),
('2727272727','Jorge','Ortega','0979999999','Av. Quito Sur'),
('2828282828','Valeria','Mora','0961111111','Av. Guayaquil Este'),
('2929292929','Andrés','Paz','0962222222','Av. Quito Norte'),
('3030303030','Natalia','Cedeño','0963333333','Av. Loja Oeste');
