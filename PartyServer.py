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
import urllib.parse
import uuid

import aiohttp
import sanic


def to_fortnite_iso(time: datetime.datetime) -> str:
    return f'{str(time)[slice(23)]}Z'.replace(' ', 'T')


def catalog_entry(template_id: str, price: int, sort_priority: int) -> dict:
    return {
        "offerId": template_id,
        "devName": f"[VIRTUAL]1 x {template_id} for {price} MtxCurrency",
        "offerType": "StaticPrice",
        "prices": [
            {
                "currencyType": "MtxCurrency",
                "currencySubType": "",
                "regularPrice": price,
                "finalPrice": price,
                "saleExpiration": "2099-12-31T00:00:00.000Z",
                "basePrice": price
            }
        ],
        "categories": [],
        "dailyLimit": -1,
        "weeklyLimit": -1,
        "monthlyLimit": -1,
        "appStoreId": [],
        "requirements": [
            {
                "requirementType": "DenyOnItemOwnership",
                "requiredId": template_id,
                "minQuantity": 1
            }
        ],
        "metaInfo": [],
        "catalogGroup": "",
        "catalogGroupPriority": 0,
        "sortPriority": sort_priority,
        "title": "",
        "shortDescription": "",
        "description": "",
        "displayAssetPath": "",
        "itemGrants": [
            {
                "templateId": template_id,
                "quantity": 1
            }
        ]
    }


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


def get_locker(account_id: str) -> dict:
    if account_id not in lockers:
        lockers[account_id] = {
            "revision": 1,
            "favorites": {
                "favorite_character": "",
                "favorite_backpack": "",
                "favorite_pickaxe": "",
                "favorite_glider": "",
                "favorite_skydivecontrail": "",
                "favorite_dance": ["", "", "", "", "", ""],
                "favorite_loadingscreen": "",
                "banner_icon": "",
                "banner_color": ""
            }
        }

    return lockers[account_id]


def profile_response(
    account_id: str,
    profile_id: str,
    season: int = 1
) -> dict:
    revision = 1
    items = {}
    attributes = {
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

    if profile_id == "athena":
        locker = get_locker(account_id)
        revision = locker["revision"]
        attributes.update(locker["favorites"])
        attributes.update({
            "season_num": season,
            "level": 100,
            "xp": 0,
            "accountLevel": 100,
            "book_level": 100,
            "book_xp": 0,
            "book_purchased": True,
            "quest_manager": {
                "dailyLoginInterval": to_fortnite_iso(
                    datetime.datetime.utcnow()
                ),
                "dailyQuestRerolls": 1
            }
        })
        today = datetime.datetime.combine(
            datetime.datetime.utcnow().date(),
            datetime.time()
        )
        quests = {
            template_id: {
                "templateId": template_id,
                "attributes": {
                    "creation_time": today.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                    "level": -1,
                    "item_seen": True,
                    "sent_new_notification": True,
                    "xp_reward_scalar": 1,
                    "quest_state": "Active",
                    "last_state_change_time": today.strftime(
                        "%Y-%m-%dT%H:%M:%S.000Z"
                    ),
                    "max_level_bonus": 0,
                    "xp": 0,
                    "favorite": False
                },
                "quantity": 1
            } for template_id in (
                "Quest:AthenaDaily_Outlive_Solo",
                "Quest:AthenaDaily_PlayMatches",
                "Quest:AthenaDaily_Solo_Top25"
            )
        }
        items = {
            template_id: {
                "templateId": template_id,
                "attributes": {
                    "max_level_bonus": 0,
                    "level": 1,
                    "item_seen": True,
                    "xp": 0,
                    "variants": [],
                    "favorite": False
                },
                "quantity": 1
            } for template_id in app.ctx.cosmetics
        }
        items.update(quests)

    return {
        "profileRevision": revision,
        "profileId": profile_id,
        "profileChangesBaseRevision": revision,
        "profileChanges": [
            {
                "changeType": "fullProfileUpdate",
                "profile": {
                    "_id": uuid.uuid4().hex,
                    "created": to_fortnite_iso(datetime.datetime.now()),
                    "updated": to_fortnite_iso(datetime.datetime.now()),
                    "rvn": revision,
                    "wipeNumber": 1,
                    "accountId": account_id,
                    "profileId": profile_id,
                    "version": "no_version",
                    "items": items,
                    "stats": {
                        "attributes": attributes
                    },
                    "commandRevision": revision - 1
                }
            }
        ],
        "profileCommandRevision": revision,
        "serverTime": to_fortnite_iso(datetime.datetime.now()),
        "responseVersion": 1
    }


config = load_config()
lockers = {}
cached_display_names = {}
app = sanic.Sanic(name="PartyServer")


async def fetch_leaderboards(playlist: str) -> list:
    async with app.ctx.session.request(
        method="GET",
        url="https://olitracker.com/api/leaderboards/wins",
        params={
            "size": {
                "pc_m0_p10": "duos",
                "pc_m0_p9": "squads"
            }.get(playlist, "solo")
        }
    ) as response:
        data = await response.json()

    entries = [
        entry for entry in data.get("entries", [])
        if entry["user_id"]
    ]
    cached_display_names.update({
        entry["user_id"]: entry["username"]
        for entry in entries
    })
    return entries


@app.listener("before_server_start")
async def create_session(app: sanic.Sanic) -> None:
    app.ctx.session = aiohttp.ClientSession()


@app.listener("before_server_start")
async def load_cosmetics(app: sanic.Sanic) -> None:
    async with app.ctx.session.request(
        method="GET",
        url="https://fortnite-api.com/v2/cosmetics"
    ) as response:
        data = await response.json()

    app.ctx.cosmetics = [
        f"{cosmetic['type']['backendValue']}:{cosmetic['id']}"
        for cosmetic in data["data"]["br"]
    ]


@app.listener("after_server_stop")
async def close_session(app: sanic.Sanic) -> None:
    await app.ctx.session.close()


@app.exception(sanic.exceptions.NotFound)
async def not_found(
    request: sanic.request.Request,
    exception: Exception
) -> sanic.response.HTTPResponse:
    print(f"[404] {request.method}: {request.url}")
    return sanic.response.empty(status=404)


@app.route("/account/api/oauth/token", methods=["POST", ], name="token")
@app.route("/account/api/oauth/verify", name="verify")
async def token(request: sanic.request.Request) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        {
            "access_token": "ACCESS_TOKEN",
            "expires_in": 28800,
            "expires_at": to_fortnite_iso(
                datetime.datetime.now() + datetime.timedelta(hours=8)
            ),
            "token_type": "bearer",
            "refresh_token": "REFRESH_TOKEN",
            "refresh_expires": 86400,
            "refresh_expires_at": to_fortnite_iso(
                datetime.datetime.now() + datetime.timedelta(hours=24)
            ),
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
async def waiting_room(
    request: sanic.request.Request
) -> sanic.response.HTTPResponse:
    return sanic.response.empty(status=204)


@app.route("account/api/oauth/sessions/kill", methods=["DELETE", ])
async def kill_token(
    request: sanic.request.Request
) -> sanic.response.HTTPResponse:
    return sanic.response.empty(status=204)


@app.route("/account/api/public/account/<account_id>")
async def account_lookup(
    request: sanic.request.Request,
    account_id: str
) -> sanic.response.HTTPResponse:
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
async def external_auths(
    request: sanic.request.Request,
    account_id: str
) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        [],
        status=200
    )


@app.route(
    "/fortnite/api/game/v2/tryPlayOnPlatform/account/<account_id>",
    methods=["POST", ]
)
async def platform_check(
    request: sanic.request.Request,
    account_id: str
) -> sanic.response.HTTPResponse:
    return sanic.response.text(
        "true",
        status=200
    )


@app.route("lightswitch/api/service/bulk/status")
async def server_status(
    request: sanic.request.Request
) -> sanic.response.HTTPResponse:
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
async def enabled_features(
    request: sanic.request.Request
) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        [],
        status=200
    )


@app.route("fortnite/api/cloudstorage/user/<account_id>")
async def cloudstorage(
    request: sanic.request.Request,
    account_id: str
) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        [],
        status=200
    )


@app.route("/fortnite/api/versioncheck")
async def version_check(
    request: sanic.request.Request
) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        {
            "type": "NO_UPDATE"
        },
        status=200
    )


@app.route("/fortnite/api/cloudstorage/system")
async def cloudstorage_system(
    request: sanic.request.Request
) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        [],
        status=200
    )


@app.route("/fortnite/api/game/v2/world/info")
async def world_info(
    request: sanic.request.Request
) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        {},
        status=200
    )


@app.route("/fortnite/api/matchmaking/session/findPlayer/<account_id>")
async def find_player(
    request: sanic.request.Request,
    account_id: str
) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        [],
        status=200
    )


@app.route(
    "/fortnite/api/stats/accountId/<account_id>/bulk/window/<window_id>"
)
async def stats(
    request: sanic.request.Request,
    account_id: str,
    window_id: str
) -> sanic.response.HTTPResponse:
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
        key: (
            max(value, trios[key])
            if key == "last_modified"
            else value + trios[key]
        )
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


@app.route(
    "/fortnite/api/cloudstorage/user/<account_id>/<file_name>",
    methods=["PUT", ]
)
async def cloudstorage_save(
    request: sanic.request.Request,
    account_id: str,
    file_name: str
) -> sanic.response.HTTPResponse:
    return sanic.response.empty(status=204)


@app.route("/friends/api/public/friends/<account_id>", methods=["PUT", ])
async def get_friends(
    request: sanic.request.Request,
    account_id: str
) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        [],
        status=200
    )


@app.route("/friends/api/public/blocklist/<account_id>")
async def get_block_list(
    request: sanic.request.Request,
    account_id: str
) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        [],
        status=200
    )


@app.route("/friends/api/public/list/fortnite/<account_id>/recentPlayers")
async def get_recent_players(
    request: sanic.request.Request,
    account_id: str
) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        [],
        status=200
    )


@app.route("/account/api/epicdomains/ssodomains")
async def sso_domains(
    request: sanic.request.Request,
    account_id: str
) -> sanic.response.HTTPResponse:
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
async def calendar(
    request: sanic.request.Request
) -> sanic.response.HTTPResponse:
    try:
        version = request.headers.get("User-Agent", "").split("-")[1]
        season = int(version.split(".")[0])
    except (IndexError, ValueError):
        season = 1

    now = datetime.datetime.utcnow()
    weekly_store_end = (
        datetime.datetime.combine(now.date(), datetime.time())
        + datetime.timedelta(days=7)
    )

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
                            "activeUntil": "2099-12-31T00:00:00.000Z",
                            "activeSince": "2019-12-31T23:59:59.999Z"
                        }
                    ],
                    "state": {
                        "activeStorefronts": [],
                        "eventNamedWeights": {},
                        "activeEvents": [],
                        "seasonNumber": season,
                        "seasonTemplateId": (
                            f"AthenaSeason:athenaseason{season}"
                        ),
                        "matchXpBonusPoints": 0,
                        "eventPunchCardTemplateId": "",
                        "seasonBegin": "2099-12-31T00:00:00.000Z",
                        "seasonEnd": "2099-12-31T00:00:00.000Z",
                        "seasonDisplayedEnd": "2099-12-31T00:00:00.000Z",
                        "weeklyStoreEnd": weekly_store_end.strftime(
                            "%Y-%m-%dT%H:%M:%S.000Z"
                        ),
                        "stwEventStoreEnd": "2099-12-31T00:00:00.000Z",
                        "stwWeeklyStoreEnd": "2099-12-31T00:00:00.000Z",
                        "dailyStoreEnd": "2099-12-31T00:00:00.000Z"
                    }
                }],
                "cacheExpire": "2099-12-31T00:00:00.000Z"
            }
        },
        "cacheIntervalMins": 99999,
        "currentTime": to_fortnite_iso(now)
    }, status=200)


@app.route(
    "/fortnite/api/game/v2/matchmakingservice/ticket/player/<account_id>",
    name="ticket"
)
@app.route(
    "/fortnite/api/matchmaking/session/<session_id>",
    name="session"
)
@app.route(
    "/fortnite/api/matchmaking/session/<session_id>/join",
    methods=["POST", ],
    name="session_join"
)
@app.route(
    "/fortnite/api/game/v2/matchmaking/account/<account_id>"
    "/session/<session_id>",
    name="session_key"
)
async def gameserver_forward(
    request: sanic.request.Request,
    **kwargs: str
) -> sanic.response.HTTPResponse:
    query_string = request.query_string
    if request.route.name.endswith(".ticket"):
        query_string += "&locker=" + urllib.parse.quote(
            json.dumps(get_locker(kwargs["account_id"]))
        )

    async with app.ctx.session.request(
        method=request.method,
        url=f"http://{config['game_server']}{request.path}",
        params=query_string,
        data=request.body
    ) as response:
        return sanic.response.raw(
            await response.read(),
            status=response.status,
            content_type=response.content_type
        )


@app.route("/fortnite/api/storefront/v2/catalog")
async def catalog(
    request: sanic.request.Request
) -> sanic.response.HTTPResponse:
    featured = {
        "AthenaCharacter:CID_029_Athena_Commando_F_Halloween": 1500,
        "AthenaCharacter:CID_030_Athena_Commando_M_Halloween": 1500
    }
    daily = {
        "AthenaCharacter:CID_025_Athena_Commando_M": 1200,
        "AthenaCharacter:CID_022_Athena_Commando_F": 1200,
        "AthenaGlider:Glider_FlowerPOwer": 500,
        "AthenaCharacter:CID_011_Athena_Commando_M": 800
    }

    return sanic.response.json(
        {
            "refreshIntervalHrs": 24,
            "dailyPurchaseHrs": 24,
            "expiration": "2099-12-31T00:00:00.000Z",
            "storefronts": [
                {
                    "name": "BRWeeklyStorefront",
                    "catalogEntries": [
                        catalog_entry(
                            template_id,
                            price,
                            len(featured) - index
                        )
                        for index, (template_id, price) in enumerate(
                            featured.items()
                        )
                    ]
                },
                {
                    "name": "BRDailyStorefront",
                    "catalogEntries": [
                        catalog_entry(
                            template_id,
                            price,
                            len(daily) - index
                        )
                        for index, (template_id, price) in enumerate(
                            daily.items()
                        )
                    ]
                }
            ]
        },
        status=200
    )


@app.route("/fortnite/api/game/v2/leaderboards/cohort/<account_id>")
async def leaderboard_cohort(
    request: sanic.request.Request,
    account_id: str
) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        {
            "accountId": account_id,
            "cohortAccounts": [account_id],
            "expiresAt": "2099-12-31T00:00:00.000Z",
            "playlist": request.args.get("playlist", "pc_m0_p2")
        },
        status=200
    )


@app.route(
    "/fortnite/api/leaderboards/type/<type_id>/stat/<stat_name>"
    "/window/<window_id>",
    methods=["POST", ]
)
async def leaderboard(
    request: sanic.request.Request,
    type_id: str,
    stat_name: str,
    window_id: str
) -> sanic.response.HTTPResponse:
    entries = []

    if type_id == "global" and stat_name.startswith("br_placetop1_"):
        page = int(request.args.get("pageNumber", 0))
        per_page = int(request.args.get("itemsPerPage", 50))
        entries = await fetch_leaderboards(stat_name[len("br_placetop1_"):])
        entries = entries[page * per_page:(page + 1) * per_page]

    return sanic.response.json(
        {
            "statName": stat_name,
            "statWindow": window_id,
            "entries": [
                {
                    "accountId": entry["user_id"],
                    "value": entry["value"],
                    "rank": entry["placement"]
                } for entry in entries
            ]
        },
        status=200
    )


@app.route("/account/api/public/account")
async def account_bulk_lookup(
    request: sanic.request.Request
) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        [
            {
                "id": account_id,
                "displayName": cached_display_names.get(
                    account_id,
                    config["displayName"]
                ),
                "externalAuths": {}
            } for account_id in request.args.getlist("accountId", [])
        ],
        status=200
    )


@app.route(
    "fortnite/api/game/v2/profile/<account_id>/dedicated_server/<command>",
    methods=["POST", ]
)
async def server_commands(
    request: sanic.request.Request,
    account_id: str,
    command: str
) -> sanic.response.HTTPResponse:
    return sanic.response.json(
        profile_response(account_id, request.args.get("profileId", "athena")),
        status=200
    )


@app.route(
    "fortnite/api/game/v2/profile/<account_id>/client/<command>",
    methods=["POST", ]
)
async def commands(
    request: sanic.request.Request,
    account_id: str,
    command: str
) -> sanic.response.HTTPResponse:
    print(request.args)

    try:
        version = request.headers.get("User-Agent", "").split("-")[1]
        season = int(version.split(".")[0])
    except (IndexError, ValueError):
        season = 1

    if command == "EquipBattleRoyaleCustomization":
        locker = get_locker(account_id)
        name = f"favorite_{request.json['slotName'].lower()}"

        if name == "favorite_dance":
            index = request.json.get("indexWithinSlot", 0)
            locker["favorites"][name][index] = request.json["itemToSlot"]
        else:
            locker["favorites"][name] = request.json["itemToSlot"]

        locker["revision"] += 1

        return sanic.response.json(
            {
                "profileRevision": locker["revision"],
                "profileId": "athena",
                "profileChangesBaseRevision": locker["revision"] - 1,
                "profileChanges": [
                    {
                        "changeType": "statModified",
                        "name": name,
                        "value": locker["favorites"][name]
                    }
                ],
                "profileCommandRevision": locker["revision"],
                "serverTime": to_fortnite_iso(datetime.datetime.now()),
                "responseVersion": 1
            },
            status=200
        )

    if command in {
        "QueryProfile",
        "ClientQuestLogin",
        "RefreshExpeditions",
        "IncrementNamedCounterStat",
        "GetMcpTimeForLogin",
        "SetMtxPlatform"
    }:
        return sanic.response.json(
            profile_response(account_id, request.args['profileId'][0], season),
            status=200
        )
    else:
        raise ValueError(f"Command you haven't setup: {request.url}.")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, single_process=True, access_log=True)
