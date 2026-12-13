"""MySQL access and parameterized LabTrack queries."""

import os

import mysql.connector


# Edit these values to match the local MySQL server used for the demo.
DB_CONFIG = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "labtrack_app",
    "password": os.environ.get("LABTRACK_DB_PASSWORD", ""),
    "database": "labtrack",
}


INVENTORY_REPORT_SQL = """
    SELECT l.lab_name, c.category_name, COUNT(a.asset_id) AS asset_count,
           COALESCE(SUM(a.purchase_cost), 0) AS total_purchase_cost
    FROM laboratories AS l
    CROSS JOIN categories AS c
    LEFT JOIN assets AS a
        ON a.lab_id = l.lab_id AND a.category_id = c.category_id
    GROUP BY l.lab_id, l.lab_name, c.category_id, c.category_name
    ORDER BY l.lab_name, c.category_name
"""

WARRANTY_REPORT_SQL = """
    SELECT a.asset_tag, a.name, l.lab_name, c.category_name,
           a.warranty_expiry,
           DATEDIFF(a.warranty_expiry, CURDATE()) AS days_remaining
    FROM assets AS a
    JOIN laboratories AS l ON l.lab_id = a.lab_id
    JOIN categories AS c ON c.category_id = a.category_id
    WHERE a.warranty_expiry BETWEEN CURDATE()
        AND DATE_ADD(CURDATE(), INTERVAL %s DAY)
    ORDER BY a.warranty_expiry, a.asset_tag
"""

OPEN_TICKETS_REPORT_SQL = """
    SELECT ir.issue_id, ir.date_reported, ir.status, ir.reported_by,
           ir.description, a.asset_tag, a.name AS asset_name, l.lab_name,
           c.category_name
    FROM issue_reports AS ir
    JOIN assets AS a ON a.asset_id = ir.asset_id
    JOIN laboratories AS l ON l.lab_id = a.lab_id
    JOIN categories AS c ON c.category_id = a.category_id
    WHERE ir.status IN ('Open', 'In Progress')
    ORDER BY ir.date_reported, ir.issue_id
"""

ASSET_LIST_SQL = """
    SELECT a.asset_id, a.asset_tag, a.name, a.brand, a.model, a.serial_no,
           a.category_id, c.category_name, a.lab_id, l.lab_name,
           a.supplier_id, s.supplier_name, a.purchase_cost, a.date_acquired,
           a.warranty_expiry, a.condition_status, a.status
    FROM assets AS a
    JOIN categories AS c ON c.category_id = a.category_id
    JOIN laboratories AS l ON l.lab_id = a.lab_id
    LEFT JOIN suppliers AS s ON s.supplier_id = a.supplier_id
    ORDER BY a.asset_id
"""

ISSUE_LIST_SQL = """
    SELECT ir.issue_id, ir.asset_id, ir.reported_by, ir.description,
           ir.date_reported, ir.status, a.asset_tag, a.name AS asset_name,
           l.lab_name
    FROM issue_reports AS ir
    JOIN assets AS a ON a.asset_id = ir.asset_id
    JOIN laboratories AS l ON l.lab_id = a.lab_id
    ORDER BY ir.date_reported DESC, ir.issue_id DESC
"""

MAINTENANCE_LIST_SQL = """
    SELECT ml.log_id, ml.asset_id, ml.issue_id, ml.performed_by,
           ml.maintenance_type, ml.description, ml.cost, ml.date_done,
           a.asset_tag, a.name AS asset_name
    FROM maintenance_logs AS ml
    JOIN assets AS a ON a.asset_id = ml.asset_id
    ORDER BY ml.date_done DESC, ml.log_id DESC
"""

LOOKUP_TABLES = {
    "laboratories": {
        "table": "laboratories",
        "primary_key": "lab_id",
        "columns": ("lab_name", "location"),
        "order_by": "lab_name",
    },
    "categories": {
        "table": "categories",
        "primary_key": "category_id",
        "columns": ("category_name", "asset_type"),
        "order_by": "category_name",
    },
    "suppliers": {
        "table": "suppliers",
        "primary_key": "supplier_id",
        "columns": ("supplier_name", "contact_no"),
        "order_by": "supplier_name",
    },
}


class Database:
    """Small connection-per-operation wrapper for the desktop application."""

    @staticmethod
    def _fetch_all(sql, params=()):
        connection = mysql.connector.connect(**DB_CONFIG)
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(sql, params)
            return cursor.fetchall()
        finally:
            connection.close()

    @staticmethod
    def _fetch_one(sql, params=()):
        connection = mysql.connector.connect(**DB_CONFIG)
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(sql, params)
            return cursor.fetchone()
        finally:
            connection.close()

    @staticmethod
    def _execute(sql, params=()):
        connection = mysql.connector.connect(**DB_CONFIG)
        try:
            cursor = connection.cursor()
            cursor.execute(sql, params)
            connection.commit()
            return cursor.lastrowid
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def laboratories(self):
        return self._fetch_all(
            "SELECT lab_id, lab_name FROM laboratories ORDER BY lab_name"
        )

    def categories(self):
        return self._fetch_all(
            "SELECT category_id, category_name FROM categories ORDER BY category_name"
        )

    def suppliers(self):
        return self._fetch_all(
            "SELECT supplier_id, supplier_name FROM suppliers ORDER BY supplier_name"
        )

    def assets_for_dropdown(self):
        return self._fetch_all(
            "SELECT asset_id, asset_tag, name FROM assets ORDER BY asset_tag"
        )

    def issues_for_asset(self, asset_id):
        return self._fetch_all(
            """SELECT issue_id, description, date_reported
               FROM issue_reports
               WHERE asset_id = %s
               ORDER BY date_reported DESC, issue_id DESC""",
            (asset_id,),
        )

    def asset(self, asset_id):
        return self._fetch_one(
            "SELECT * FROM assets WHERE asset_id = %s", (asset_id,)
        )

    def reports(self, warranty_days=30):
        return {
            "inventory": self._fetch_all(INVENTORY_REPORT_SQL),
            "warranties": self._fetch_all(WARRANTY_REPORT_SQL, (warranty_days,)),
            "tickets": self._fetch_all(OPEN_TICKETS_REPORT_SQL),
        }

    def dashboard_summary(self):
        sql = """
            SELECT
                (SELECT COUNT(*) FROM assets) AS total_assets,
                (SELECT COUNT(*) FROM assets WHERE status = 'Active') AS active_assets,
                (SELECT COUNT(*) FROM assets WHERE status = 'Under Repair')
                    AS under_repair_assets,
                (SELECT COUNT(*) FROM issue_reports
                 WHERE status IN ('Open', 'In Progress')) AS open_tickets
        """
        return self._fetch_one(sql)

    def assets(self):
        return self._fetch_all(ASSET_LIST_SQL)

    def issues(self):
        return self._fetch_all(ISSUE_LIST_SQL)

    def maintenance_logs(self):
        return self._fetch_all(MAINTENANCE_LIST_SQL)

    def lookup_records(self, kind):
        spec = LOOKUP_TABLES[kind]
        columns = (spec["primary_key"],) + spec["columns"]
        column_sql = ", ".join("`{}`".format(column) for column in columns)
        sql = "SELECT {} FROM `{}` ORDER BY `{}`".format(
            column_sql, spec["table"], spec["order_by"]
        )
        return self._fetch_all(sql)

    def insert_lookup(self, kind, values):
        spec = LOOKUP_TABLES[kind]
        columns = ", ".join("`{}`".format(column) for column in spec["columns"])
        placeholders = ", ".join("%s" for _ in spec["columns"])
        sql = "INSERT INTO `{}` ({}) VALUES ({})".format(
            spec["table"], columns, placeholders
        )
        return self._execute(sql, tuple(values))

    def update_lookup(self, kind, values, record_id):
        spec = LOOKUP_TABLES[kind]
        assignments = ", ".join(
            "`{}` = %s".format(column) for column in spec["columns"]
        )
        sql = "UPDATE `{}` SET {} WHERE `{}` = %s".format(
            spec["table"], assignments, spec["primary_key"]
        )
        return self._execute(sql, tuple(values) + (record_id,))

    def delete_lookup(self, kind, record_id):
        spec = LOOKUP_TABLES[kind]
        sql = "DELETE FROM `{}` WHERE `{}` = %s".format(
            spec["table"], spec["primary_key"]
        )
        return self._execute(sql, (record_id,))

    def insert_asset(self, values):
        sql = """
            INSERT INTO assets
                (asset_tag, name, brand, model, serial_no, category_id, lab_id,
                 supplier_id, purchase_cost, date_acquired, warranty_expiry,
                 condition_status, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        return self._execute(sql, values)

    def update_asset(self, values, asset_id):
        sql = """
            UPDATE assets
            SET asset_tag = %s, name = %s, brand = %s, model = %s,
                serial_no = %s, category_id = %s, lab_id = %s,
                supplier_id = %s, purchase_cost = %s, date_acquired = %s,
                warranty_expiry = %s, condition_status = %s, status = %s
            WHERE asset_id = %s
        """
        return self._execute(sql, values + (asset_id,))

    def delete_asset(self, asset_id):
        return self._execute(
            "DELETE FROM assets WHERE asset_id = %s", (asset_id,)
        )

    def insert_issue(self, values):
        return self._execute(
            """INSERT INTO issue_reports
               (asset_id, reported_by, description, status)
               VALUES (%s, %s, %s, %s)""",
            values,
        )

    def update_issue_status(self, status, issue_id):
        return self._execute(
            "UPDATE issue_reports SET status = %s WHERE issue_id = %s",
            (status, issue_id),
        )

    def update_issue_details(self, reported_by, description, issue_id):
        return self._execute(
            """UPDATE issue_reports
               SET reported_by = %s, description = %s
               WHERE issue_id = %s""",
            (reported_by, description, issue_id),
        )

    def insert_maintenance_log(self, values):
        return self._execute(
            """INSERT INTO maintenance_logs
               (asset_id, issue_id, performed_by, maintenance_type,
                description, cost, date_done)
               VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            values,
        )
