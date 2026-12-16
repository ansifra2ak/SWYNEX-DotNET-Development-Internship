CREATE TABLE IF NOT EXISTS "__EFMigrationsHistory" (
    "MigrationId" TEXT NOT NULL CONSTRAINT "PK___EFMigrationsHistory" PRIMARY KEY,
    "ProductVersion" TEXT NOT NULL
);

BEGIN TRANSACTION;
CREATE TABLE "Orders" (
    "order_id" TEXT NOT NULL CONSTRAINT "PK_Orders" PRIMARY KEY,
    "customer_id" TEXT NOT NULL,
    "total" TEXT NOT NULL,
    "status" TEXT NOT NULL,
    "created_date" TEXT NOT NULL,
    CONSTRAINT "CK_Orders_Customer" CHECK (length(trim(customer_id)) > 0),
    CONSTRAINT "CK_Orders_ID" CHECK (length(trim(order_id)) > 0),
    CONSTRAINT "CK_Orders_Status" CHECK (status IN ('open','pending','closed')),
    CONSTRAINT "CK_Orders_Total" CHECK (CAST(total AS NUMERIC) >= 0)
);

INSERT INTO "__EFMigrationsHistory" ("MigrationId", "ProductVersion")
VALUES ('20261216125202_InitialCreate', '10.0.10');

COMMIT;

