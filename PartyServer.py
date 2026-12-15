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
import json
import os
import sys
import uuid

import aiohttp
import sanic


def to_fortnite_iso(time: datetime.datetime) -> str:
    return f'{str(time)[slice(23)]}Z'.replace(' ', 'T')


def load_config() -> dict:
    if not os.path.isfile("config.json"):
        with open("config.json", "w") as file:
            json.dump(
                {
                    "displayName": "PartyServer",
                    "game_server": "127.0.0.1:7777"
                },
                file,
                indent=4
            )

    with open("config.json", "r") as file:
        return json.load(file)


config = load_config()
app = sanic.Sanic(name="PartyServer")


@app.listener("before_server_start")
async def create_session(app: sanic.Sanic) -> None:
    app.ctx.session = aiohttp.ClientSession()


@app.listener("after_server_stop")
async def close_session(app: sanic.Sanic) -> None:
    await app.ctx.session.close()


@app.exception(sanic.exceptions.NotFound)
async def not_found(request: sanic.request.Request, exception: Exception) -> sanic.response.HTTPResponse:
    print(f"[404] {request.method}: {request.url}")
    return sanic.response.empty(status=404)


@app.route("/account/api/oauth/token", methods=["POST", ], name="token")
@app.route("/account/api/oauth/verify", name="verify")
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
            "displayName": config["displayName"],
            "app": "fortnite",
            "in_app_id": "ACCOUNT_ID",
            "device_id": "DEVICE_ID"
        },
        status=200
    )


@app.route("/waitingroom/api/waitingroom")
async def waiting_room(request: sanic.request.Request) -> sanic.response.HTTPResponse:
    return sanic.response.empty(status=204)


@app.route("account/api/oauth/sessions/kill", methods=["DELETE", ])
async def kill_token(request: sanic.request.Request) -> sanic.response.HTTPResponse:
    return sanic.response.empty(status=204)


@app.route("/account/api/public/account/<account_id>")
async def account_lookup(request: sanic.request.Request, account_id: str) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        {
            "id": account_id,
            "displayName": config["displayName"],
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
    async with app.ctx.session.request(
        method="GET",
        url="https://olitracker.com/api/stats/6c2ce028998a4b35a5ebf0ba655d1236"
    ) as response:
        data = await response.json()

    solo = data["stats"]["lifetime"]["all"]["both"]["solo"]
    duos = data["stats"]["lifetime"]["all"]["both"]["duos"]
    trios = data["stats"]["lifetime"]["all"]["both"]["trios"]
    squads = data["stats"]["lifetime"]["all"]["both"]["squads"]

    squads = {
        key: max(value, trios[key]) if key == "last_modified" else value + trios[key]
        for key, value in squads.items()
    }

    playlists = {
        2: (solo, "placetop10", "placetop25"),
        10: (duos, "placetop5", "placetop12"),
        9: (squads, "placetop3", "placetop6")
    }

    stats = {
        f"br_{name}_pc_m0_p{playlist}": value
        for playlist, (mode, top_3_5_10, top_6_12_25) in playlists.items()
        for name, value in {
            "placetop1": mode["wins"],
            top_3_5_10: mode["top_3_5_10"],
            top_6_12_25: mode["top_6_12_25"],
            "kills": mode["kills"],
            "matchesplayed": mode["matches_played"],
            "minutesplayed": mode["time_played"],
            "score": mode["score"],
            "lastmodified": mode["last_modified"]
        }.items()
    }

    return sanic.response.json(
        [
            {
                "name": name,
                "value": value,
                "window": window_id,
                "ownerType": 1
            } for name, value in stats.items()
        ],
        status=200
    )


@app.route("/fortnite/api/cloudstorage/user/<account_id>/<file_name>", methods=["PUT", ])
async def cloudstorage_save(request: sanic.request.Request, account_id: str, file_name: str) -> sanic.response.HTTPResponse:
    return sanic.response.empty(status=204)


@app.route("/friends/api/public/friends/<account_id>", methods=["PUT", ])
async def get_friends(request: sanic.request.Request, account_id: str) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        [],
        status=200
    )


@app.route("/friends/api/public/blocklist/<account_id>")
async def get_block_list(request: sanic.request.Request, account_id: str) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        [],
        status=200
    )


@app.route("/friends/api/public/list/fortnite/<account_id>/recentPlayers")
async def get_recent_players(request: sanic.request.Request, account_id: str) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        [],
        status=200
    )


@app.route("/account/api/epicdomains/ssodomains")
async def sso_domains(request: sanic.request.Request, account_id: str) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        [
            "unrealengine.com",
            "unrealtournament.com",
            "fortnite.com",
            "epicgames.com"
        ],
        status=200
    )


@app.route("/fortnite/api/calendar/v1/timeline")
async def calendar(request: sanic.request.Request) -> sanic.response.HTTPResponse:
    try:
        version = request.headers.get("User-Agent", "").split("-")[1]
        season = int(version.split(".")[0])
    except (IndexError, ValueError):
        season = 1

    return sanic.response.json({
        "channels": {
            "standalone-store": {},
            "client-matchmaking": {},
            "tk": {},
            "featured-islands": {},
            "community-votes": {},
            "client-events": {
                "states": [{
                    "validFrom": "2020-05-21T18:36:38.383Z",
                    "activeEvents": [
                        {
                            "eventType": f"EventFlag.LobbySeason{season}",
                            "activeUntil": "9999-12-31T23:59:59.999Z",
                            "activeSince": "2019-12-31T23:59:59.999Z"
                        }
                    ],
                    "state": {
                        "activeStorefronts": [],
                        "eventNamedWeights": {},
                        "activeEvents": [],
                        "seasonNumber": season,
                        "seasonTemplateId": f"AthenaSeason:athenaseason{season}",
                        "matchXpBonusPoints": 0,
                        "eventPunchCardTemplateId": "",
                        "seasonBegin": "9999-12-31T23:59:59.999Z",
                        "seasonEnd": "9999-12-31T23:59:59.999Z",
                        "seasonDisplayedEnd": "9999-12-31T23:59:59.999Z",
                        "weeklyStoreEnd": "9999-12-31T23:59:59.999Z",
                        "stwEventStoreEnd": "9999-12-31T23:59:59.999Z",
                        "stwWeeklyStoreEnd": "9999-12-31T23:59:59.999Z",
                        "dailyStoreEnd": "9999-12-31T23:59:59.999Z"
                    }
                }],
                "cacheExpire": "9999-12-31T23:59:59.999Z"
            }
        },
        "cacheIntervalMins": 99999,
        "currentTime": to_fortnite_iso(datetime.datetime.utcnow())
    }, status=200)


@app.route("/fortnite/api/game/v2/matchmakingservice/ticket/player/<account_id>", name="ticket")
@app.route("/fortnite/api/matchmaking/session/<session_id>", name="session")
@app.route("/fortnite/api/matchmaking/session/<session_id>/join", methods=["POST", ], name="session_join")
@app.route("/fortnite/api/game/v2/matchmaking/account/<account_id>/session/<session_id>", name="session_key")
async def gameserver_forward(request: sanic.request.Request, **kwargs: str) -> sanic.response.HTTPResponse:
    async with app.ctx.session.request(
        method=request.method,
        url=f"http://{config['game_server']}{request.path}",
        params=request.query_string,
        data=request.body
    ) as response:
        return sanic.response.raw(
            await response.read(),
            status=response.status,
            content_type=response.content_type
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

    if command in {
        "QueryProfile",
        "ClientQuestLogin",
        "RefreshExpeditions",
        "IncrementNamedCounterStat",
        "GetMcpTimeForLogin"
    }:
        return sanic.response.json(
            response,
            status=200
        )
    else:
        raise ValueError(f"Command you haven't setup: {request.url}.")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, single_process=True, access_log=True)
