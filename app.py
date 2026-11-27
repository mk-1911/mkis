
import os

from dotenv import load_dotenv
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
)

from database import (
    get_database_overview,
    get_table_data,
    get_schema_details,
)

from sql_runner import run_sql_script


load_dotenv()

app = Flask(__name__)

app.secret_key = os.getenv("FLASK_SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("Set FLASK_SECRET_KEY in your .env file.")

app.config.update({
    "DB_HOST": os.getenv("DB_HOST", ""),
    "DB_PORT": int(os.getenv("DB_PORT", "5432")),
    "DB_NAME": os.getenv("DB_NAME", "postgres"),
    "DB_USER": os.getenv("DB_USER", ""),
    "DB_PASSWORD": os.getenv("DB_PASSWORD", ""),
    "DB_SCHEMA": os.getenv("DB_SCHEMA", "mkis"),
    "SESSION_COOKIE_HTTPONLY": True,
    "SESSION_COOKIE_SAMESITE": "Lax",
})


TRANSLATIONS = {
    "en": {
        "brand_subtitle": "MARKETING INFORMATION SYSTEM",
        "workspace": "WORKSPACE",
        "main_page": "Main Page",
        "schema_page": "Schema Page",
        "database": "DATABASE",
        "connected": "PostgreSQL",
        "light_mode": "Light mode",
        "dark_mode": "Dark mode",
        "overview": "Overview",
        "database_overview": "Database Overview",
        "overview_description": "Explore your marketing database and execute SQL queries.",
        "total_tables": "TOTAL TABLES",
        "total_records": "TOTAL RECORDS",
        "database_schema": "DATABASE SCHEMA",
        "database_tables": "Database Tables",
        "database_tables_description": "Select a table to browse its records.",
        "browse_records": "Browse records",
        "open_table": "Open table",
        "view_schema": "View schema",
        "sql_editor": "SQL Script Editor",
        "sql_description": "Run read-only SQL queries against your database.",
        "read_only": "READ ONLY",
        "postgresql": "PostgreSQL",
        "sql_placeholder": "-- Write your SQL query here\nSELECT * FROM mkis.customers LIMIT 10;",
        "allowed_commands": "Allowed: SELECT, WITH, VALUES, SHOW, EXPLAIN",
        "run_script": "Run Script",
        "query_results": "Query Results",
        "statements_executed": "statement(s) executed",
        "rows": "rows",
        "no_records": "No records returned.",
        "completed_no_rows": "Statement completed without returning rows.",
        "structure": "Database Structure",
        "structure_description": "Inspect tables, columns, data types, keys and relationships.",
        "tables_discovered": "tables discovered in the",
        "columns": "columns",
        "primary_key": "Primary Key",
        "foreign_key": "Foreign Key",
        "not_nullable": "Not Nullable",
        "browse_table": "Browse table",
        "table_browser": "Table Browser",
        "search_records": "Search records",
        "search_description": "Search across all fields in this table.",
        "search_placeholder": "Search table records...",
        "search": "Search",
        "clear": "Clear",
        "total_records_label": "Total records",
        "current_page": "Current page",
        "records_shown": "records shown",
        "previous": "Previous",
        "next": "Next",
        "page": "Page",
        "of": "of",
        "no_matching_records": "No matching records.",
        "null": "NULL",
        "database_error": "Database connection error",
        "query_error": "SQL execution failed",
        "schema_error": "Could not load schema",
        "table_error": "Could not load table",
        "unknown_table": "Unknown table.",
        "no_tables": "No tables found in the selected schema.",
        "no_schema": "No schema information available.",
        "query_empty": "Enter a SQL script first.",
        "query_invalid": "Invalid SQL statement.",
        "query_limit": "Maximum 20 statements per script.",
        "query_readonly": "Only read-only SQL statements are allowed.",
        "footer": "Marketing Information System",
        "language": "العربية",
    },
    "ar": {
        "brand_subtitle": "نظام المعلومات التسويقية",
        "workspace": "مساحة العمل",
        "main_page": "الصفحة الرئيسية",
        "schema_page": "هيكل قاعدة البيانات",
        "database": "قاعدة البيانات",
        "connected": "PostgreSQL متصل",
        "light_mode": "الوضع الفاتح",
        "dark_mode": "الوضع الداكن",
        "overview": "نظرة عامة",
        "database_overview": "نظرة عامة على قاعدة البيانات",
        "overview_description": "استكشف قاعدة البيانات التسويقية ونفّذ استعلامات SQL.",
        "total_tables": "إجمالي الجداول",
        "total_records": "إجمالي السجلات",
        "database_schema": "مخطط قاعدة البيانات",
        "database_tables": "جداول قاعدة البيانات",
        "database_tables_description": "اختر جدولاً لاستعراض سجلاته.",
        "browse_records": "استعراض السجلات",
        "open_table": "فتح الجدول",
        "view_schema": "عرض الهيكل",
        "sql_editor": "محرر أوامر SQL",
        "sql_description": "نفّذ استعلامات SQL للقراءة فقط على قاعدة البيانات.",
        "read_only": "للقراءة فقط",
        "postgresql": "PostgreSQL",
        "sql_placeholder": "-- اكتب استعلام SQL هنا\nSELECT * FROM mkis.customers LIMIT 10;",
        "allowed_commands": "المسموح: SELECT و WITH و VALUES و SHOW و EXPLAIN",
        "run_script": "تنفيذ الأوامر",
        "query_results": "نتائج الاستعلام",
        "statements_executed": "أمر تم تنفيذه",
        "rows": "سجلات",
        "no_records": "لا توجد سجلات.",
        "completed_no_rows": "تم تنفيذ الأمر دون إرجاع سجلات.",
        "structure": "هيكل قاعدة البيانات",
        "structure_description": "استعرض الجداول والأعمدة وأنواع البيانات والمفاتيح والعلاقات.",
        "tables_discovered": "جداول داخل مخطط",
        "columns": "أعمدة",
        "primary_key": "مفتاح أساسي",
        "foreign_key": "مفتاح خارجي",
        "not_nullable": "غير قابل للقيمة الفارغة",
        "browse_table": "استعراض الجدول",
        "table_browser": "مستعرض الجداول",
        "search_records": "البحث في السجلات",
        "search_description": "ابحث في جميع حقول هذا الجدول.",
        "search_placeholder": "ابحث في سجلات الجدول...",
        "search": "بحث",
        "clear": "مسح",
        "total_records_label": "إجمالي السجلات",
        "current_page": "الصفحة الحالية",
        "records_shown": "سجلات معروضة",
        "previous": "السابق",
        "next": "التالي",
        "page": "صفحة",
        "of": "من",
        "no_matching_records": "لا توجد سجلات مطابقة.",
        "null": "فارغ",
        "database_error": "خطأ في الاتصال بقاعدة البيانات",
        "query_error": "فشل تنفيذ استعلام SQL",
        "schema_error": "تعذر تحميل هيكل قاعدة البيانات",
        "table_error": "تعذر تحميل الجدول",
        "unknown_table": "جدول غير معروف.",
        "no_tables": "لا توجد جداول في المخطط المحدد.",
        "no_schema": "لا توجد معلومات عن هيكل قاعدة البيانات.",
        "query_empty": "أدخل أوامر SQL أولاً.",
        "query_invalid": "استعلام SQL غير صالح.",
        "query_limit": "الحد الأقصى 20 أمراً في كل تشغيل.",
        "query_readonly": "يسمح فقط باستعلامات القراءة.",
        "footer": "نظام المعلومات التسويقية",
        "language": "English",
    },
}


@app.context_processor
def inject_globals():
    language = session.get("language", "en")

    if language not in TRANSLATIONS:
        language = "en"

    return {
        "schema_name": app.config["DB_SCHEMA"],
        "lang": language,
        "t": TRANSLATIONS[language],
        "direction": "rtl" if language == "ar" else "ltr",
    }


@app.route("/language/<language>")
def set_language(language):
    if language in ("en", "ar"):
        session["language"] = language

    return redirect(request.referrer or url_for("main"))


@app.route("/")
def main():
    try:
        overview = get_database_overview()

        return render_template(
            "main.html",
            overview=overview,
            results=None,
            script="",
        )

    except Exception:
        app.logger.exception("Dashboard loading failed")
        flash("database_error", "error")

        return render_template(
            "main.html",
            overview={
                "schema": app.config["DB_SCHEMA"],
                "tables": 0,
                "total_records": 0,
                "counts": {},
            },
            results=None,
            script="",
        )


@app.route("/run-script", methods=["POST"])
def run_script():
    script = request.form.get("script", "")

    try:
        results = run_sql_script(script)
        overview = get_database_overview()

        return render_template(
            "main.html",
            overview=overview,
            results=results,
            script=script,
        )

    except ValueError as error:
        flash(str(error), "error")

    except Exception:
        app.logger.exception("SQL execution failed")
        flash("query_error", "error")

    return redirect(url_for("main"))


@app.route("/schema")
def schema():
    try:
        details = get_schema_details()

        return render_template(
            "schema.html",
            schema=details,
        )

    except Exception:
        app.logger.exception("Schema loading failed")
        flash("schema_error", "error")

        return render_template(
            "schema.html",
            schema={},
        )


@app.route("/table/<table_name>")
def table(table_name):
    try:
        page = request.args.get("page", 1, type=int)
        search = request.args.get("search", "").strip()

        data = get_table_data(
            table_name=table_name,
            page=page,
            per_page=25,
            search=search,
        )

        return render_template(
            "table.html",
            table_name=table_name,
            data=data,
            search=search,
        )

    except ValueError:
        flash("unknown_table", "error")
        return redirect(url_for("main"))

    except Exception:
        app.logger.exception("Table loading failed")
        flash("table_error", "error")
        return redirect(url_for("main"))


@app.errorhandler(404)
def not_found(error):
    return redirect(url_for("main"))


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true",
    )
