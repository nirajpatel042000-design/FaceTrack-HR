from flask import render_template
from flask_login import login_required

from app.dashboard import dashboard
from app.dashboard.services import DashboardService


@dashboard.route("/")
@login_required
def index():

    stats = DashboardService.statistics()

    return render_template(
        "dashboard/index.html",
        **stats
    )