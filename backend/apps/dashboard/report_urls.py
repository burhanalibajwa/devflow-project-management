from django.urls import path

from . import report_views as views

app_name = "reports"

urlpatterns = [
    path("task-completion/", views.TaskCompletionReportView.as_view(), name="task-completion"),
    path("project-progress/", views.ProjectProgressReportView.as_view(), name="project-progress"),
    path("team-productivity/", views.TeamProductivityReportView.as_view(), name="team-productivity"),
    path("overdue-tasks/", views.OverdueTasksReportView.as_view(), name="overdue-tasks"),
    path(
        "priority-distribution/",
        views.PriorityDistributionReportView.as_view(),
        name="priority-distribution",
    ),
    path("status-distribution/", views.StatusDistributionReportView.as_view(), name="status-distribution"),
]
