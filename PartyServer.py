# -*- coding: utf-8 -*-

"""
“Commons Clause” License Condition v1.0
Copyright Oli 2020

The Software is provided to you by the Licensor under the
License, as defined below, subject to the following condition.

Without limiting other conditions in the License, the grant
of rights under the License will not include, and the License
does not grant to you, the right to Sell the Software.

For purposes of the foregoing, “Sell” means practicing any or
all of the rights granted to you under the License to provide
to third parties, for a fee or other consideration (including
without limitation fees for hosting or consulting/ support
services related to the Software), a product or service whose
value derives, entirely or substantially, from the functionality
of the Software. Any license notice or attribution required by
the License must also include this Commons Clause License
Condition notice.

Software: PartyServer

License: Apache 2.0
"""

import datetime
import sys
import uuid

import sanic


def to_fortnite_iso(time: datetime.datetime) -> str:
    return f'{str(time)[slice(23)]}Z'.replace(' ', 'T')


app = sanic.Sanic(name="PartyServer")


@app.exception(sanic.exceptions.NotFound)
async def not_found(request: sanic.request.Request, exception: Exception) -> sanic.response.HTTPResponse:
    print(f"[404] {request.method}: {request.url}")
    return sanic.response.empty(status=404)


@app.route("/account/api/oauth/token", methods=["POST", ])
async def token(request: sanic.request.Request) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        {
            "access_token": "ACCESS_TOKEN",
            "expires_in": 28800,
            "expires_at": to_fortnite_iso(datetime.datetime.now() + datetime.timedelta(hours=8)),
            "token_type": "bearer",
            "refresh_token": "REFRESH_TOKEN",
            "refresh_expires": 86400,
            "refresh_expires_at": to_fortnite_iso(datetime.datetime.now() + datetime.timedelta(hours=24)),
            "account_id": "ACCOUNT_ID",
            "client_id": "CLIENT_ID",
            "internal_client": True,
            "client_service": "fortnite",
            "displayName": "Oli",
            "app": "fortnite",
            "in_app_id": "ACCOUNT_ID",
            "device_id": "DEVICE_ID"
        },
        status=200
    )


@app.route("/waitingroom/api/waitingroom")
async def waiting_room(request: sanic.request.Request) -> sanic.response.HTTPResponse:
    return sanic.response.text(
        "",
        status=204
    )


@app.route("account/api/oauth/sessions/kill", methods=["DELETE", ])
async def kill_token(request: sanic.request.Request) -> sanic.response.HTTPResponse:
    return sanic.response.text(
        "",
        status=204
    )


@app.route("/account/api/public/account/<account_id>")
async def account_lookup(request: sanic.request.Request, account_id: str) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        {
            "id": account_id,
            "displayName": "Oli",
            "name": 'PARTYSERVER',
            "email": "PARTYSERVER@gmail.com",
            "failedLoginAttempts": 0,
            "lastLogin": "2020-05-11T21:14:12.698Z",
            "numberOfDisplayNameChanges": 0,
            "ageGroup": "UNKNOWN",
            "headless": False,
            "country": "GB",
            "lastName": "PARTYSERVER",
            "preferredLanguage": "en",
            "canUpdateDisplayName": True,
            "tfaEnabled": False,
            "emailVerified": True,
            "minorVerified": False,
            "minorExpected": False,
            "minorStatus": "UNKNOWN"
        },
        status=200
    )


@app.route("/account/api/public/account/<account_id>/externalAuths")
async def external_auths(request: sanic.request.Request, account_id: str) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        [],
        status=200
    )


@app.route("/fortnite/api/game/v2/tryPlayOnPlatform/account/<account_id>", methods=["POST", ])
async def platform_check(request: sanic.request.Request, account_id: str) -> sanic.response.HTTPResponse:
    return sanic.response.text(
        "true",
        status=200
    )


@app.route("lightswitch/api/service/bulk/status")
async def server_status(request: sanic.request.Request) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        [
            {
                "serviceInstanceId": request.args.get(
                    "serviceId", "fortnite"
                ).lower(),
                "status": "UP",
                "message": "Up",
                "maintenanceUri": None,
                "overrideCatalogIds": [
                    "a7f138b2e51945ffbfdacc1af0541053"
                ],
                "allowedActions": [
                    "PLAY",
                    "DOWNLOAD"
                ],
                "banned": False,
                "launcherInfoDTO": {
                    "appName": "Fortnite",
                    "catalogItemId": "4fe75bbc5a674f4f9b356b5c90567da5",
                    "namespace": "fn"
                }
            }
        ],
        status=200
    )

@app.route("/fortnite/api/game/v2/enabled_features")
async def enabled_features(request: sanic.request.Request) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        [],
        status=200
    )


@app.route("fortnite/api/cloudstorage/user/<account_id>")
async def cloudstorage(request: sanic.request.Request, account_id: str) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        [],
        status=200
    )


@app.route("/fortnite/api/versioncheck")
async def version_check(request: sanic.request.Request) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        {
            "type": "NO_UPDATE"
        },
        status=200
    )


@app.route("/fortnite/api/cloudstorage/system")
async def cloudstorage_system(request: sanic.request.Request) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        [],
        status=200
    )


@app.route("/fortnite/api/game/v2/world/info")
async def world_info(request: sanic.request.Request) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        {},
        status=200
    )


@app.route("/fortnite/api/matchmaking/session/findPlayer/<account_id>")
async def find_player(request: sanic.request.Request, account_id: str) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        [],
        status=200
    )


@app.route("/fortnite/api/stats/accountId/<account_id>/bulk/window/<window_id>")
async def stats(request: sanic.request.Request, account_id: str, window_id: str) -> sanic.response.HTTPResponse:
    playlists = {
        2: {
            "placetop1": 42,
            "placetop10": 158,
            "placetop25": 310,
            "kills": 1420,
            "matchesplayed": 650,
            "minutesplayed": 6420,
            "score": 128450
        },
        10: {
            "placetop1": 67,
            "placetop5": 189,
            "placetop12": 342,
            "kills": 1105,
            "matchesplayed": 540,
            "minutesplayed": 5870,
            "score": 112380
        },
        9: {
            "placetop1": 93,
            "placetop3": 201,
            "placetop6": 376,
            "kills": 1830,
            "matchesplayed": 810,
            "minutesplayed": 9150,
            "score": 186720
        }
    }

    last_modified = int(datetime.datetime.now().timestamp())

    return sanic.response.json(
        [
            {
                "name": f"br_{stat}_pc_m0_p{playlist}",
                "value": value,
                "window": window_id,
                "ownerType": 1
            }
            for playlist, values in playlists.items()
            for stat, value in {**values, "lastmodified": last_modified}.items()
        ],
        status=200
    )


@app.route("fortnite/api/game/v2/profile/<account_id>/client/<command>", methods=["POST", ])
async def commands(request: sanic.request.Request, account_id: str, command: str) -> sanic.response.HTTPResponse:
    print(request.args)

    response = {
        "profileRevision": 1,
        "profileId": request.args['profileId'][0],
        "profileChangesBaseRevision": 1,
        "profileChanges": [
            {
                "changeType": "fullProfileUpdate",
                "profile": {
                    "_id": uuid.uuid4().hex,
                    "created": to_fortnite_iso(datetime.datetime.now()),
                    "updated": to_fortnite_iso(datetime.datetime.now()),
                    "rvn": 1,
                    "wipeNumber": 1,
                    "accountId": account_id,
                    "profileId": request.args['profileId'][0],
                    "version": "no_version",
                    "items": {},
                    "stats": {
                        "attributes": {
                            "named_counters": {
                                "SubGameSelectCount_Campaign": {
                                    "current_count": 0,
                                    "last_incremented_time": ""
                                },
                                "SubGameSelectCount_Athena": {
                                    "current_count": 0,
                                    "last_incremented_time": ""
                                }
                            }
                        }
                    },
                    "commandRevision": 0
                }
            }
        ],
        "profileCommandRevision": 1,
        "serverTime": to_fortnite_iso(datetime.datetime.now()),
        "responseVersion": 1
    }

    if command == "QueryProfile":
        return sanic.response.json(
            response,
            status=200
        )
    elif command == "ClientQuestLogin":
        return sanic.response.json(
            response,
            status=200
        )
    elif command == "RefreshExpeditions":
        return sanic.response.json(
            response,
            status=200
        )
    else:
        raise ValueError(f"Command you haven't setup: {request.url}.")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, single_process=True, access_log=True)
