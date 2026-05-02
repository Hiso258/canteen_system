-- ============================================================
--  CANTEEN MANAGEMENT SYSTEM — SQL Server Schema
--  Company / Office Canteen
-- ============================================================
CREATE DATABASE CANTEEN;
GO 
USE CANTEEN;
GO
-- ============================================================
--  TABLES
-- ============================================================

-- 1. EMPLOYEE (Customer)
CREATE TABLE Employee (
    employee_id   INT IDENTITY(1,1) PRIMARY KEY,
    full_name     NVARCHAR(100)  NOT NULL,
    email         NVARCHAR(100)  UNIQUE NOT NULL,
    phone         VARCHAR(20),
    department    NVARCHAR(100),
    role          VARCHAR(20)    NOT NULL DEFAULT 'staff'   -- 'staff' | 'admin'
                                 CHECK (role IN ('staff','admin')),
    balance       DECIMAL(12,2)  NOT NULL DEFAULT 0.00,
    is_active     BIT            NOT NULL DEFAULT 1,
    created_at    DATETIME       NOT NULL DEFAULT GETDATE()
);
GO

-- 2. CATEGORY
CREATE TABLE Category (
    category_id   INT IDENTITY(1,1) PRIMARY KEY,
    name          NVARCHAR(100)  NOT NULL UNIQUE,
    description   NVARCHAR(255),
    is_active     BIT            NOT NULL DEFAULT 1
);
GO

-- 3. FOOD
CREATE TABLE Food (
    food_id       INT IDENTITY(1,1) PRIMARY KEY,
    category_id   INT            NOT NULL REFERENCES Category(category_id),
    name          NVARCHAR(150)  NOT NULL,
    description   NVARCHAR(255),
    price         DECIMAL(10,2)  NOT NULL CHECK (price >= 0),
    is_available  BIT            NOT NULL DEFAULT 1,
    created_at    DATETIME       NOT NULL DEFAULT GETDATE()
);
GO

-- 4. INVENTORY
CREATE TABLE Inventory (
    inventory_id  INT IDENTITY(1,1) PRIMARY KEY,
    ingredient    NVARCHAR(150)  NOT NULL,
    quantity      DECIMAL(10,2)  NOT NULL DEFAULT 0,
    unit          NVARCHAR(30)   NOT NULL DEFAULT 'kg',
    min_stock     DECIMAL(10,2)  NOT NULL DEFAULT 1,
    updated_at    DATETIME       NOT NULL DEFAULT GETDATE()
);
GO

-- 5. ORDER (header)
CREATE TABLE [Order] (
    order_id      INT IDENTITY(1,1) PRIMARY KEY,
    employee_id   INT            NOT NULL REFERENCES Employee(employee_id),
    order_date    DATETIME       NOT NULL DEFAULT GETDATE(),
    status        VARCHAR(20)    NOT NULL DEFAULT 'pending'
                                 CHECK (status IN ('pending','confirmed','completed','cancelled')),
    total_amount  DECIMAL(12,2)  NOT NULL DEFAULT 0.00,
    notes         NVARCHAR(255)
);
GO

-- 6. ORDER DETAIL
CREATE TABLE OrderDetail (
    detail_id     INT IDENTITY(1,1) PRIMARY KEY,
    order_id      INT            NOT NULL REFERENCES [Order](order_id),
    food_id       INT            NOT NULL REFERENCES Food(food_id),
    quantity      INT            NOT NULL CHECK (quantity > 0),
    unit_price    DECIMAL(10,2)  NOT NULL,
    subtotal      AS (quantity * unit_price) PERSISTED
);
GO

-- 7. PAYMENT
CREATE TABLE Payment (
    payment_id    INT IDENTITY(1,1) PRIMARY KEY,
    order_id      INT            NOT NULL UNIQUE REFERENCES [Order](order_id),
    employee_id   INT            NOT NULL REFERENCES Employee(employee_id),
    amount        DECIMAL(12,2)  NOT NULL,
    method        VARCHAR(20)    NOT NULL DEFAULT 'balance'
                                 CHECK (method IN ('balance','cash','transfer')),
    status        VARCHAR(20)    NOT NULL DEFAULT 'pending'
                                 CHECK (status IN ('pending','success','failed')),
    paid_at       DATETIME
);
GO

-- ============================================================
--  TRIGGERS
-- ============================================================

-- Trigger: Auto-create Payment record when Order is confirmed
GO
CREATE TRIGGER trg_order_create_payment
ON [Order]
AFTER INSERT
AS
BEGIN
    SET NOCOUNT ON;

    INSERT INTO Payment (order_id, employee_id, amount, status)
    SELECT i.order_id, i.employee_id, i.total_amount, 'pending'
    FROM inserted i
    WHERE i.status = 'confirmed';
END;
GO

-- Trigger: Deduct employee balance when payment succeeds
CREATE TRIGGER trg_payment_deduct_balance
ON Payment
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;

    ;WITH Changed AS (
        SELECT i.payment_id, i.employee_id, i.amount
        FROM inserted i
        JOIN deleted d ON i.payment_id = d.payment_id
        WHERE d.status = 'pending'
          AND i.status = 'success'
    )

    UPDATE e
    SET e.balance = e.balance - c.amount
    FROM Employee e
    JOIN Changed c ON e.employee_id = c.employee_id;

    UPDATE p
    SET paid_at = GETDATE()
    FROM Payment p
    JOIN Changed c ON p.payment_id = c.payment_id;
END;
GO

-- Trigger: Update Order total when OrderDetail changes
GO
CREATE TRIGGER trg_orderdetail_update_total
ON OrderDetail
AFTER INSERT, UPDATE, DELETE
AS
BEGIN
    SET NOCOUNT ON;

    -- Lấy tất cả order_id bị ảnh hưởng
    ;WITH ChangedOrders AS (
        SELECT order_id FROM inserted
        UNION
        SELECT order_id FROM deleted
    )

    UPDATE o
    SET total_amount = ISNULL(od.total, 0)
    FROM [Order] o
    JOIN (
        SELECT order_id, SUM(subtotal) AS total
        FROM OrderDetail
        GROUP BY order_id
    ) od ON o.order_id = od.order_id
    WHERE o.order_id IN (SELECT order_id FROM ChangedOrders);
END;
GO

-- ============================================================
--  VIEWS
-- ============================================================

-- View: Food with category name (JOIN)
IF OBJECT_ID('vw_FoodWithCategory', 'V') IS NOT NULL
    DROP VIEW vw_FoodWithCategory;
GO

CREATE VIEW vw_FoodWithCategory AS
SELECT
    f.food_id,
    f.name          AS food_name,
    f.description,
    f.price,
    f.is_available,
    c.category_id,
    c.name          AS category_name,
    f.created_at
FROM Food f
JOIN Category c ON f.category_id = c.category_id;
GO

-- View: Order summary per employee (SUM)
IF OBJECT_ID('vw_OrderSummary', 'V') IS NOT NULL
    DROP VIEW vw_OrderSummary;
GO

CREATE VIEW vw_OrderSummary AS
SELECT
    o.order_id,
    o.order_date,
    o.status,
    o.total_amount,
    o.notes,
    e.employee_id,
    e.full_name,
    e.department,
    SUM(od.quantity) AS total_items
FROM [Order] o
JOIN Employee e     ON o.employee_id = e.employee_id
LEFT JOIN OrderDetail od ON o.order_id = od.order_id
GROUP BY
    o.order_id, o.order_date, o.status, o.total_amount, o.notes,
    e.employee_id, e.full_name, e.department;
GO

-- View: Payment details with order & employee info
IF OBJECT_ID('vw_PaymentDetail', 'V') IS NOT NULL
    DROP VIEW vw_PaymentDetail;
GO

CREATE VIEW vw_PaymentDetail AS
SELECT
    p.payment_id,
    p.amount,
    p.method,
    p.status        AS payment_status,
    p.paid_at,
    o.order_id,
    o.order_date,
    o.status        AS order_status,
    e.employee_id,
    e.full_name,
    e.department
FROM Payment p
JOIN [Order]   o ON p.order_id = o.order_id
JOIN Employee  e ON p.employee_id = e.employee_id;
GO
-- View: Admin dashboard summary (tổng hợp)
IF OBJECT_ID('vw_AdminDashboard', 'V') IS NOT NULL
    DROP VIEW vw_AdminDashboard;
GO

CREATE VIEW vw_AdminDashboard AS
SELECT
    (SELECT COUNT(*) FROM Employee WHERE is_active = 1) AS total_employees,

    (SELECT COUNT(*) FROM Food WHERE is_available = 1) AS total_foods,

    (SELECT COUNT(*) 
     FROM [Order] 
     WHERE order_date >= CAST(GETDATE() AS DATE)
       AND order_date <  DATEADD(DAY, 1, CAST(GETDATE() AS DATE))
    ) AS orders_today,

    (SELECT ISNULL(SUM(amount), 0) 
     FROM Payment 
     WHERE status = 'success'
       AND paid_at >= CAST(GETDATE() AS DATE)
       AND paid_at <  DATEADD(DAY, 1, CAST(GETDATE() AS DATE))
    ) AS revenue_today,

    (SELECT ISNULL(SUM(amount), 0) 
     FROM Payment 
     WHERE status = 'success'
       AND paid_at >= DATEFROMPARTS(YEAR(GETDATE()), MONTH(GETDATE()), 1)
       AND paid_at <  DATEADD(MONTH, 1, DATEFROMPARTS(YEAR(GETDATE()), MONTH(GETDATE()), 1))
    ) AS revenue_this_month,

    (SELECT COUNT(*) 
     FROM Inventory 
     WHERE quantity < min_stock
    ) AS low_stock_items;
GO
-- ============================================================
--  STORED PROCEDURES
-- ============================================================

-- Place a new order with details
IF OBJECT_ID('sp_PlaceOrder', 'P') IS NOT NULL
    DROP PROCEDURE sp_PlaceOrder;
GO

CREATE PROCEDURE sp_PlaceOrder
    @employee_id INT,
    @notes NVARCHAR(255) = NULL,
    @order_id INT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;

    BEGIN TRY
        BEGIN TRAN;

        -- Validate employee
        IF NOT EXISTS (
            SELECT 1 FROM Employee WHERE employee_id = @employee_id
        )
        BEGIN
            RAISERROR(N'Employee không tồn tại', 16, 1);
            ROLLBACK TRAN;
            RETURN;
        END

        INSERT INTO [Order] (employee_id, status, notes)
        VALUES (@employee_id, 'confirmed', @notes);

        SET @order_id = CAST(SCOPE_IDENTITY() AS INT);

        COMMIT TRAN;
    END TRY
    BEGIN CATCH
        ROLLBACK TRAN;
        THROW;
    END CATCH
END;
GO

-- Add item to order
IF OBJECT_ID('sp_AddOrderDetail', 'P') IS NOT NULL
    DROP PROCEDURE sp_AddOrderDetail;
GO

CREATE PROCEDURE sp_AddOrderDetail
    @order_id INT,
    @food_id INT,
    @quantity INT
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @price DECIMAL(10,2);

    BEGIN TRY
        BEGIN TRAN;

        -- Validate order
        IF NOT EXISTS (
            SELECT 1 FROM [Order] WHERE order_id = @order_id
        )
        BEGIN
            RAISERROR(N'Order không tồn tại', 16, 1);
            ROLLBACK TRAN;
            RETURN;
        END

        -- Validate food
        SELECT @price = price 
        FROM Food 
        WHERE food_id = @food_id;

        IF @price IS NULL
        BEGIN
            RAISERROR(N'Food không tồn tại', 16, 1);
            ROLLBACK TRAN;
            RETURN;
        END

        -- Validate quantity
        IF @quantity <= 0
        BEGIN
            RAISERROR(N'Số lượng phải > 0', 16, 1);
            ROLLBACK TRAN;
            RETURN;
        END

        -- Nếu đã tồn tại thì cộng dồn
        IF EXISTS (
            SELECT 1 
            FROM OrderDetail 
            WHERE order_id = @order_id AND food_id = @food_id
        )
        BEGIN
            UPDATE OrderDetail
            SET quantity = quantity + @quantity
            WHERE order_id = @order_id AND food_id = @food_id;
        END
        ELSE
        BEGIN
            INSERT INTO OrderDetail (order_id, food_id, quantity, unit_price)
            VALUES (@order_id, @food_id, @quantity, @price);
        END

        COMMIT TRAN;
    END TRY
    BEGIN CATCH
        ROLLBACK TRAN;
        THROW;
    END CATCH
END;
GO

-- Process payment
IF OBJECT_ID('sp_ProcessPayment', 'P') IS NOT NULL
    DROP PROCEDURE sp_ProcessPayment;
GO

CREATE PROCEDURE sp_ProcessPayment
    @order_id INT,
    @method VARCHAR(20) = 'balance'
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @emp_id INT, 
            @amount DECIMAL(12,2), 
            @balance DECIMAL(12,2);

    BEGIN TRY
        BEGIN TRAN;

        -- Lock order
        SELECT @emp_id = employee_id, @amount = total_amount
        FROM [Order] WITH (UPDLOCK, ROWLOCK)
        WHERE order_id = @order_id;

        IF @emp_id IS NULL
        BEGIN
            RAISERROR(N'Order không tồn tại', 16, 1);
            ROLLBACK TRAN;
            RETURN;
        END

        -- Lock employee
        SELECT @balance = balance
        FROM Employee WITH (UPDLOCK, ROWLOCK)
        WHERE employee_id = @emp_id;

        -- Check balance
        IF @method = 'balance' AND @balance < @amount
        BEGIN
            RAISERROR(N'Không đủ số dư', 16, 1);
            ROLLBACK TRAN;
            RETURN;
        END

        -- Insert hoặc update payment
        IF NOT EXISTS (SELECT 1 FROM Payment WHERE order_id = @order_id)
        BEGIN
            INSERT INTO Payment (order_id, employee_id, amount, method, status)
            VALUES (@order_id, @emp_id, @amount, @method, 'pending');
        END
        ELSE
        BEGIN
            UPDATE Payment
            SET method = @method
            WHERE order_id = @order_id;
        END

        -- Update trạng thái
        UPDATE Payment
        SET status = 'success'
        WHERE order_id = @order_id
          AND status <> 'success';

        UPDATE [Order]
        SET status = 'completed'
        WHERE order_id = @order_id;

        COMMIT TRAN;
    END TRY
    BEGIN CATCH
        ROLLBACK TRAN;
        THROW;
    END CATCH
END;
GO

-- Top-up employee balance
IF OBJECT_ID('sp_TopUpBalance', 'P') IS NOT NULL
    DROP PROCEDURE sp_TopUpBalance;
GO

CREATE PROCEDURE sp_TopUpBalance
    @employee_id INT,
    @amount DECIMAL(12,2)
AS
BEGIN
    SET NOCOUNT ON;

    BEGIN TRY
        BEGIN TRAN;

        -- Validate amount
        IF @amount <= 0
        BEGIN
            RAISERROR(N'Số tiền nạp phải lớn hơn 0', 16, 1);
            ROLLBACK TRAN;
            RETURN;
        END

        -- Check employee tồn tại + lock row
        IF NOT EXISTS (
            SELECT 1 FROM Employee WITH (UPDLOCK, ROWLOCK)
            WHERE employee_id = @employee_id
        )
        BEGIN
            RAISERROR(N'Employee không tồn tại', 16, 1);
            ROLLBACK TRAN;
            RETURN;
        END

        -- Update balance
        UPDATE Employee
        SET balance = balance + @amount
        WHERE employee_id = @employee_id;

        COMMIT TRAN;
    END TRY
    BEGIN CATCH
        ROLLBACK TRAN;
        THROW;
    END CATCH
END;
GO

-- ============================================================
--  SAMPLE DATA
-- ============================================================

INSERT INTO Category (name, description) VALUES
    (N'Cơm', N'Rice dishes'),
    (N'Phở / Bún', N'Noodle dishes'),
    (N'Đồ uống', N'Beverages'),
    (N'Tráng miệng', N'Desserts');

INSERT INTO Employee (full_name, email, phone, department, role, balance) VALUES
    (N'Nguyễn Văn An',   'an.nguyen@company.com',  '0901111111', N'IT',          'admin', 500000),
    (N'Trần Thị Bình',   'binh.tran@company.com',  '0902222222', N'HR',          'staff', 200000),
    (N'Lê Minh Cường',   'cuong.le@company.com',   '0903333333', N'Finance',     'staff', 150000),
    (N'Phạm Thu Dung',   'dung.pham@company.com',  '0904444444', N'Marketing',   'staff', 300000),
    (N'Hoàng Văn Em',    'em.hoang@company.com',   '0905555555', N'Operations',  'staff', 0);

INSERT INTO Food (category_id, name, price) VALUES
    (1, N'Cơm sườn', 35000),
    (1, N'Cơm gà', 32000),
    (1, N'Cơm thập cẩm', 40000),
    (2, N'Phở bò', 45000),
    (2, N'Bún bò Huế', 40000),
    (3, N'Nước ngọt', 10000),
    (3, N'Trà đá', 5000),
    (3, N'Cà phê sữa', 20000),
    (4, N'Chè đậu xanh', 15000),
    (4, N'Bánh flan', 20000);

INSERT INTO Inventory (ingredient, quantity, unit, min_stock) VALUES
    (N'Gạo',        50, 'kg', 10),
    (N'Thịt heo',   20, 'kg',  5),
    (N'Thịt bò',    15, 'kg',  5),
    (N'Rau xanh',    8, 'kg',  2),
    (N'Bánh phở',   10, 'kg',  3),
    (N'Đường',       5, 'kg',  2),
    (N'Nước mắm',    3, 'lít', 1);
GO


USE CANTEEN;
GO

-- =========================
-- Logins / Users / Roles
-- (idempotent)
-- =========================

-- logins (server-level)
IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = 'admin_user')
    CREATE LOGIN admin_user WITH PASSWORD = 'Admin@123', CHECK_POLICY = OFF, CHECK_EXPIRATION = OFF;
IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = 'cashier_user')
    CREATE LOGIN cashier_user WITH PASSWORD = 'Cashier@123', CHECK_POLICY = OFF, CHECK_EXPIRATION = OFF;
IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = 'staff_user')
    CREATE LOGIN staff_user WITH PASSWORD = 'Staff@123', CHECK_POLICY = OFF, CHECK_EXPIRATION = OFF;

-- users (database-level)
IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = 'admin')
    CREATE USER admin FOR LOGIN admin_user;
IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = 'cashier')
    CREATE USER cashier FOR LOGIN cashier_user;
IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = 'staff')
    CREATE USER staff FOR LOGIN staff_user;

-- phan quyen
IF IS_ROLEMEMBER('db_owner', 'admin') <> 1
    ALTER ROLE db_owner ADD MEMBER admin;

IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE type = 'R' AND name = 'CashierRole')
    CREATE ROLE CashierRole;
 -- Tables (cashier only needs to read + update order status for cancel)
 GRANT SELECT ON dbo.[Order]      TO CashierRole;
 GRANT SELECT ON dbo.OrderDetail  TO CashierRole;
 GRANT SELECT ON dbo.Payment      TO CashierRole;
 GRANT SELECT ON dbo.Food         TO CashierRole;
 GRANT SELECT ON dbo.Category     TO CashierRole;
 GRANT SELECT ON dbo.Employee     TO CashierRole;
 GRANT UPDATE (status) ON dbo.[Order] TO CashierRole;
 
 -- Views used by the UI
 GRANT SELECT ON dbo.vw_OrderSummary      TO CashierRole;
 GRANT SELECT ON dbo.vw_FoodWithCategory TO CashierRole;
 GRANT SELECT ON dbo.vw_PaymentDetail    TO CashierRole;
 
 -- Stored procedures used by the UI
 GRANT EXECUTE ON dbo.sp_PlaceOrder      TO CashierRole;
 GRANT EXECUTE ON dbo.sp_AddOrderDetail  TO CashierRole;
 GRANT EXECUTE ON dbo.sp_ProcessPayment  TO CashierRole;
 
IF NOT EXISTS (
    SELECT 1
    FROM sys.database_role_members drm
    JOIN sys.database_principals r ON r.principal_id = drm.role_principal_id
    JOIN sys.database_principals m ON m.principal_id = drm.member_principal_id
    WHERE r.name = 'CashierRole' AND m.name = 'cashier'
)
    ALTER ROLE CashierRole ADD MEMBER cashier;
 
IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE type = 'R' AND name = 'StaffRole')
    CREATE ROLE StaffRole;
 -- Staff manages menu data (no access to payments/orders, no de/activation)
 GRANT SELECT                 ON dbo.Employee TO StaffRole;
 GRANT SELECT, INSERT         ON dbo.Food     TO StaffRole;
 GRANT SELECT, INSERT         ON dbo.Category TO StaffRole;
 GRANT UPDATE (name, category_id, price, description, is_available) ON dbo.Food TO StaffRole;
 GRANT UPDATE (name, description) ON dbo.Category TO StaffRole;
 
 -- Views used by the UI
 GRANT SELECT ON dbo.vw_FoodWithCategory TO StaffRole;
IF NOT EXISTS (
    SELECT 1
    FROM sys.database_role_members drm
    JOIN sys.database_principals r ON r.principal_id = drm.role_principal_id
    JOIN sys.database_principals m ON m.principal_id = drm.member_principal_id
    WHERE r.name = 'StaffRole' AND m.name = 'staff'
)
    ALTER ROLE StaffRole ADD MEMBER staff;
