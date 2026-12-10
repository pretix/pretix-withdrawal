#
# This file is part of pretix (Community Edition).
#
# Copyright (C) 2014-2020  Raphael Michel and contributors
# Copyright (C) 2020-today pretix GmbH and contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero General
# Public License as published by the Free Software Foundation in version 3 of the License.
#
# ADDITIONAL TERMS APPLY: Pursuant to Section 7 of the GNU Affero General Public License, additional terms are
# applicable granting you additional permissions and placing additional restrictions on your usage of this software.
# Please refer to the pretix LICENSE file to obtain the full terms applicable to this work. If you did not receive
# this file, see <https://pretix.eu/about/en/license>.
#
# This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied
# warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU Affero General Public License for more
# details.
#
# You should have received a copy of the GNU Affero General Public License along with this program.  If not, see
# <https://www.gnu.org/licenses/>.
#
import pytest
from django.utils.timezone import now
from django_scopes import scope
from pretix.base.models import Event, Organizer, Team, User

from pretix_withdrawal.models import Withdrawal


@pytest.fixture
def organizer():
    o = Organizer.objects.create(name="Dummy", slug="dummy")
    with scope(organizer=o):
        yield o


@pytest.fixture
def event(organizer):
    event = Event.objects.create(
        organizer=organizer, name="Dummy", slug="dummy", date_from=now()
    )
    return event


@pytest.fixture
def event2(organizer):
    event = Event.objects.create(
        organizer=organizer, name="Dummy2", slug="dummy2", date_from=now()
    )
    return event


@pytest.fixture
def user(event):
    user = User.objects.create_user("dummy@dummy.dummy", "dummy")
    team = Team.objects.create(
        organizer=event.organizer, limit_event_permissions={"event.orders:read": True}
    )
    team.members.add(user)
    team.limit_events.add(event)
    return user


@pytest.fixture
def withdrawal(event):
    w = Withdrawal.objects.create(
        event=event,
        organizer=event.organizer,
    )
    return w


@pytest.fixture
def withdrawal2(event2):
    w = Withdrawal.objects.create(
        event=event2,
        organizer=event2.organizer,
    )
    return w


@pytest.mark.django_db
def test_specific_event_permission_limited(
    client, event, event2, user, withdrawal, withdrawal2
):
    client.login(email=user.email, password="dummy")

    assert user.has_event_permission(event.organizer, event, "event.orders:read")
    response = client.get(f"/control/organizer/dummy/withdrawals/{withdrawal.pk}")
    assert response.status_code == 200

    assert not user.has_event_permission(event2.organizer, event2, "event.orders:read")
    response = client.get(f"/control/organizer/dummy/withdrawals/{withdrawal2.pk}")
    assert response.status_code == 404

    response = client.get("/control/organizer/dummy/withdrawals")
    content = response.content.decode()
    assert f"withdrawals/{withdrawal.pk}" in content
    assert f"withdrawals/{withdrawal2.pk}" not in content
