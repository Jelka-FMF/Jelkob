from functools import partial
from itertools import product

from django.contrib.contenttypes.models import ContentType
from prometheus_client import Gauge

from .models import PXTProject, Project, PythonProject, Submission

EDITOR_PROJECTS = Gauge(
    "jelkob_editor_projects",
    "Number of editor projects stored.",
    ["editor"],
)

EDITOR_SUBMISSIONS = Gauge(
    "jelkob_editor_submissions",
    "Number of editor submissions stored.",
    ["editor", "reviewed", "approved"],
)


def count_projects(editor):
    return Project.objects.instance_of(editor).count()


def count_submissions(editor, reviewed, approved):
    return Submission.objects.filter(
        project__polymorphic_ctype=ContentType.objects.get_for_model(editor),
        reviewed=reviewed,
        approved=approved,
    ).count()


for editor, name in (
    (PXTProject, "jelkly"),
    (PythonProject, "jelkonda"),
):
    EDITOR_PROJECTS.labels(name).set_function(partial(count_projects, editor))

    for reviewed, approved in product((True, False), (True, False, None)):
        EDITOR_SUBMISSIONS.labels(
            name,
            str(reviewed).lower(),
            str(approved).lower(),
        ).set_function(partial(count_submissions, editor, reviewed, approved))
