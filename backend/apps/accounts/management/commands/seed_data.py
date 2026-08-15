from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.organizations.models import Organization, OrganizationMember
from apps.projects.models import Project, ProjectMember
from apps.teams.models import Team, TeamMember
from apps.tasks.models import Task, TaskLabel
from apps.comments.models import Comment
from apps.activity.services import log_activity

User = get_user_model()

# Development-only credentials. Never used outside local seeding, and the
# password is intentionally simple + clearly documented in the README as
# dev-only. Do not reuse this pattern for any deployed environment.
DEV_PASSWORD = "DevFlow123!"

SEED_USERS = [
    {"name": "Ali Raza", "username": "ali", "email": "ali@devflow.local", "is_staff": True, "is_superuser": True},
    {"name": "Ahmed Khan", "username": "ahmed", "email": "ahmed@devflow.local"},
    {"name": "Sara Malik", "username": "sara", "email": "sara@devflow.local"},
    {"name": "Zainab Iqbal", "username": "zainab", "email": "zainab@devflow.local"},
    {"name": "Bilal Hassan", "username": "bilal", "email": "bilal@devflow.local"},
]

ORG_NAME = "DevFlow Technologies"

TEAMS = ["Development", "Design", "Marketing", "QA"]

PROJECTS = [
    {"name": "E-Commerce Platform", "status": "ACTIVE", "priority": "HIGH", "team": "Development"},
    {"name": "Mobile Application", "status": "PLANNING", "priority": "MEDIUM", "team": "Development"},
    {"name": "Company Website", "status": "ACTIVE", "priority": "MEDIUM", "team": "Design"},
]


class Command(BaseCommand):
    help = (
        "Seed development-only data for DevFlow: users, one organization, "
        "teams, and projects. Tasks/comments/activity are added once those "
        "apps exist (Phase 5+)."
    )

    @transaction.atomic
    def handle(self, *args, **options):
        users_by_username = self._seed_users()
        organization = self._seed_organization(users_by_username)
        teams_by_name = self._seed_teams(organization, users_by_username)
        projects_by_name = self._seed_projects(organization, teams_by_name, users_by_username)
        tasks_by_title = self._seed_tasks(organization, projects_by_name, users_by_username)
        self._seed_comments_and_activity(organization, projects_by_name, tasks_by_title, users_by_username)

        self.stdout.write(self.style.SUCCESS("\nSeed complete."))
        self.stdout.write(
            self.style.WARNING(
                f"All seeded users share the DEV-ONLY password: {DEV_PASSWORD}\n"
                "Do not use this in any non-local environment."
            )
        )

    def _seed_users(self):
        users = {}
        for entry in SEED_USERS:
            entry = dict(entry)
            username = entry["username"]

            existing = User.objects.filter(email=entry["email"]).first()
            if existing:
                self.stdout.write(self.style.WARNING(f"Skipping existing user {entry['email']}"))
                users[username] = existing
                continue

            is_superuser = entry.pop("is_superuser", False)
            is_staff = entry.pop("is_staff", False)

            if is_superuser:
                user = User.objects.create_superuser(password=DEV_PASSWORD, **entry)
            else:
                user = User.objects.create_user(password=DEV_PASSWORD, **entry)
                if is_staff:
                    user.is_staff = True
                    user.save(update_fields=["is_staff"])

            users[username] = user
            self.stdout.write(self.style.SUCCESS(f"Created user {user.email}"))

        return users

    def _seed_organization(self, users):
        owner = users["ali"]
        organization, created = Organization.objects.get_or_create(
            name=ORG_NAME, defaults={"owner": owner, "description": "DevFlow's own internal workspace."}
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f"Created organization {organization.name}"))
        else:
            self.stdout.write(self.style.WARNING(f"Organization {organization.name} already exists"))

        role_map = {
            "ali": OrganizationMember.Role.OWNER,
            "ahmed": OrganizationMember.Role.ADMIN,
            "sara": OrganizationMember.Role.PROJECT_MANAGER,
            "zainab": OrganizationMember.Role.MEMBER,
            "bilal": OrganizationMember.Role.MEMBER,
        }
        for username, role in role_map.items():
            OrganizationMember.objects.get_or_create(
                organization=organization, user=users[username], defaults={"role": role}
            )

        return organization

    def _seed_teams(self, organization, users):
        leader_map = {
            "Development": "sara",
            "Design": "zainab",
            "Marketing": "bilal",
            "QA": "ahmed",
        }
        teams = {}
        for name in TEAMS:
            team, created = Team.objects.get_or_create(
                organization=organization,
                name=name,
                defaults={"team_leader": users[leader_map[name]]},
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f"Created team {name}"))
            teams[name] = team
            for username in users:
                TeamMember.objects.get_or_create(team=team, user=users[username])

        return teams

    def _seed_projects(self, organization, teams, users):
        created_projects = {}
        for entry in PROJECTS:
            project, created = Project.objects.get_or_create(
                organization=organization,
                name=entry["name"],
                defaults={
                    "status": entry["status"],
                    "priority": entry["priority"],
                    "team": teams[entry["team"]],
                    "project_manager": users["sara"],
                },
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f"Created project {project.name}"))
            for username in ("ali", "sara", "ahmed"):
                ProjectMember.objects.get_or_create(project=project, user=users[username])
            created_projects[entry["name"]] = project
        return created_projects

    def _seed_tasks(self, organization, projects, users):
        label_defs = [
            ("bug", "#ef4444"),
            ("feature", "#3d6bfa"),
            ("chore", "#64748b"),
            ("urgent", "#f59e0b"),
        ]
        labels = {}
        for name, color in label_defs:
            label, _ = TaskLabel.objects.get_or_create(
                organization=organization, name=name, defaults={"color": color}
            )
            labels[name] = label

        project = projects["E-Commerce Platform"]
        task_defs = [
            {
                "title": "Set up payment gateway integration",
                "description": "Integrate Stripe for checkout and subscriptions.",
                "status": "IN_PROGRESS",
                "priority": "HIGH",
                "assignee": "sara",
                "reporter": "ali",
                "label_names": ["feature", "urgent"],
                "position": 0,
            },
            {
                "title": "Fix cart total rounding bug",
                "description": "Totals are off by a cent on some tax rates.",
                "status": "TODO",
                "priority": "MEDIUM",
                "assignee": "ahmed",
                "reporter": "sara",
                "label_names": ["bug"],
                "position": 0,
            },
            {
                "title": "Write onboarding docs for new devs",
                "description": "",
                "status": "TODO",
                "priority": "LOW",
                "assignee": "zainab",
                "reporter": "ali",
                "label_names": ["chore"],
                "position": 1,
            },
            {
                "title": "Design product listing page",
                "description": "Responsive grid, filters, sort controls.",
                "status": "IN_REVIEW",
                "priority": "MEDIUM",
                "assignee": "zainab",
                "reporter": "sara",
                "label_names": ["feature"],
                "position": 0,
            },
            {
                "title": "Set up CI pipeline",
                "description": "Run backend + frontend tests on every PR.",
                "status": "DONE",
                "priority": "HIGH",
                "assignee": "bilal",
                "reporter": "ali",
                "label_names": ["chore"],
                "position": 0,
            },
        ]

        for entry in task_defs:
            task, created = Task.objects.get_or_create(
                project=project,
                title=entry["title"],
                defaults={
                    "description": entry["description"],
                    "status": entry["status"],
                    "priority": entry["priority"],
                    "assignee": users[entry["assignee"]],
                    "reporter": users[entry["reporter"]],
                    "position": entry["position"],
                },
            )
            if created:
                task.labels.set([labels[name] for name in entry["label_names"]])
                self.stdout.write(self.style.SUCCESS(f"Created task {task.title}"))

        return {entry["title"]: Task.objects.get(project=project, title=entry["title"]) for entry in task_defs}

    def _seed_comments_and_activity(self, organization, projects, tasks, users):
        project = projects["E-Commerce Platform"]
        payment_task = tasks["Set up payment gateway integration"]

        if not Comment.objects.filter(task=payment_task).exists():
            Comment.objects.create(
                task=payment_task,
                author=users["ali"],
                content="@sara can you confirm the sandbox keys are ready for this?",
            )
            Comment.objects.create(
                task=payment_task,
                author=users["sara"],
                content="Yes, sandbox keys are in the shared vault. Starting on the webhook handler today.",
            )
            self.stdout.write(self.style.SUCCESS("Created sample comments"))

        if not payment_task.activity_logs.exists():
            log_activity(
                organization=organization,
                actor=users["ali"],
                verb="created_task",
                description=f'Ali created task "{payment_task.title}"',
                project=project,
                task=payment_task,
            )
            log_activity(
                organization=organization,
                actor=users["ahmed"],
                verb="assigned_task",
                description=f'Ahmed assigned "{payment_task.title}" to Sara',
                project=project,
                task=payment_task,
            )
            log_activity(
                organization=organization,
                actor=users["sara"],
                verb="changed_status",
                description=f'Sara changed status on "{payment_task.title}": TODO \u2192 IN_PROGRESS',
                project=project,
                task=payment_task,
            )
            self.stdout.write(self.style.SUCCESS("Created sample activity log entries"))
