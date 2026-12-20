app_name = "ozone"
app_title = "Ozone"
app_publisher = "QualityPoint"
app_description = "A waste management app"
app_email = "erp@qp.sa"
app_license = "gpl-3.0"
app_home = "/desk/ozone"

# Apps
# ------------------

required_apps = ["naqel"]  # the producer dashboard works on naqel's Facility and Service Request

# Each item in the list will be shown as an app in the apps page
add_to_apps_screen = [
	{
		"name": "ozone",
		"logo": "/assets/ozone/icons/logo.svg",
		"title": "Ozone",
		"route": app_home,
		# Hidden from Website Users (producers): otherwise Frappe would send them to this Desk app after
		# logging in instead of their dashboard (docs/producer_dashboard/routing.md)
		"has_permission": "erpnext.check_app_permission",
	}
]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
app_include_css = "/assets/ozone/css/ozone.css"
# app_include_js = "/assets/ozone/js/ozone.js"

# include js, css files in header of web template
# web_include_css = "/assets/ozone/css/ozone.css"
# web_include_js = "/assets/ozone/js/ozone.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "ozone/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
app_include_icons = ["/assets/ozone/icons/module-icons.svg"]

# Home Pages
# ----------

# application home page (will override Website Settings)
home_page = "frontend"

# The website SPA (frontend/): `/` is home_page; each other language's pages live under its
# prefix. Every top-level SPA path needs a rule here, or a full page load returns Frappe's 404.
# /login replaces Frappe's own login page (frontend/src/router/routes.ts).
website_route_rules = [
	{"from_route": "/en", "to_route": "frontend"},
	{"from_route": "/en/<path:app_path>", "to_route": "frontend"},
	{"from_route": "/capabilities", "to_route": "frontend"},
	{"from_route": "/naqel", "to_route": "frontend"},
	{"from_route": "/login", "to_route": "frontend"},
	{"from_route": "/signup", "to_route": "frontend"},
	{"from_route": "/forgot-password", "to_route": "frontend"},
	# The producer dashboard (docs/producer_dashboard/)
	{"from_route": "/dashboard", "to_route": "frontend"},
	{"from_route": "/dashboard/<path:app_path>", "to_route": "frontend"},
]

# Producers (Website Users) land on their dashboard after any kind of login; staff keep the Desk
get_website_user_home_page = "ozone.auth.get_website_user_home_page"

# A producer may open its own facilities only (ozone/producer.py)
has_website_permission = {"Facility": "ozone.producer.facility_website_permission"}

# Frappe's own About Us and Contact Us pages (frappe/www/about.py, contact.py) are public and
# can't be switched off: send them to the landing page's sections instead.
website_redirects = [
	{"source": "/about", "target": "/#about"},
	{"source": "/contact", "target": "/#contact"},
]

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# The waste transport contract's print format (Service Quotation) reads its data through this
jinja = {"methods": ["ozone.contract_print.waste_transport_contract"]}

# Installation
# ------------

# before_install = "ozone.install.before_install"
# after_install = "ozone.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "ozone.uninstall.before_uninstall"
# after_uninstall = "ozone.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "ozone.utils.before_app_install"
# after_app_install = "ozone.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "ozone.utils.before_app_uninstall"
# after_app_uninstall = "ozone.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "ozone.build.after_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "ozone.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

doc_events = {
	# A Customer made from a Lead lists the Lead's website users in its Portal Users
	"Customer": {"after_insert": "ozone.producer.carry_lead_users"},
	# The producer's notifications in its dashboard, when Ozone's team acts on its records (ozone/notifications.py)
	"Service Quotation": {"on_update": "ozone.notifications.quotation_sent"},
	# naqel works the request by status, never submitted (task CON-S003)
	"Service Request": {"on_update": "ozone.notifications.clarification_asked"},
	# An offered contract waits for the client's answer (task CON-S020); a submitted one is issued
	"Service Contract": {
		"on_update": "ozone.notifications.contract_offered",
		"on_submit": "ozone.notifications.contract_issued",
	},
	# The contract's payment received, or the bank transfer the client reported refused (CON-S019)
	"Payment Entry": {
		"on_submit": "ozone.notifications.payment_received",
		"on_trash": "ozone.notifications.transfer_refused",
	},
}

# After paying a contract online, the payer goes back to the Contracts page (Moyasar's hook; task CON-S027, CON-Q115)
moyasar_return_page = ["ozone.portal.contracts.return_page"]

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"ozone.tasks.all"
# 	],
# 	"daily": [
# 		"ozone.tasks.daily"
# 	],
# 	"hourly": [
# 		"ozone.tasks.hourly"
# 	],
# 	"weekly": [
# 		"ozone.tasks.weekly"
# 	],
# 	"monthly": [
# 		"ozone.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "ozone.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "ozone.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "ozone.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "ozone.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["ozone.utils.before_request"]
# after_request = ["ozone.utils.after_request"]

# Job Events
# ----------
# before_job = ["ozone.utils.before_job"]
# after_job = ["ozone.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"ozone.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []
