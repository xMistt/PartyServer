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

import asyncio
import datetime
import hashlib
import json
import os
import sys
import urllib.parse
import uuid
import re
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


def get_build(request: sanic.request.Request) -> str:
    user_agent = request.headers.get("User-Agent", "")

    version = re.search(r"Release-(\d+(?:\.\d+)+)", user_agent)
    if version:
        return version.group(1)

    changelist = re.search(r"CL-(\d+)", user_agent)
    if changelist:
        return f"CL-{changelist.group(1)}"

    return "unknown"


class PartyServer:
    def __init__(self) -> None:
        self.config = load_config()
        self.username = self.config["displayName"]
        self.account_id = uuid.uuid5(
            uuid.NAMESPACE_OID,
            self.username.lower()
        ).hex
        self.lockers = {}
        self.cached_display_names = {}
        self.cosmetics = []
        self.cosmetic_variants = {}
        self.session = None
        self.hotfix = (
            '[EpicContentService]\n'
            'GameDev="http://127.0.0.1:8080/content/api/pages/fortnite-game"\n'
            'Prod="http://127.0.0.1:8080/content/api/pages/fortnite-game"\n'
        ).encode()

        self.sanic_app = sanic.Sanic(name="PartyServer", log_config={
            "version": 1,
            "sanic.root": {
                "level": "WARNING"
            }
        })

    def get_locker(self, account_id: str, build: str) -> dict:
        path = f"cache/{self.account_id}/{build}/locker.json"

        if path not in self.lockers and os.path.isfile(path):
            with open(path, "r") as file:
                self.lockers[path] = json.load(file)

        if path not in self.lockers:
            self.lockers[path] = {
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

        return self.lockers[path]

    def profile_response(
        self,
        account_id: str,
        profile_id: str,
        build: str,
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
            locker = self.get_locker(account_id, build)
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
                "season_match_boost": 120,
                "season_friend_match_boost": 40,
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
                        "creation_time": today.strftime(
                            "%Y-%m-%dT%H:%M:%S.000Z"
                        ),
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
                        "variants": [
                            {
                                **variant,
                                "active": locker.get("variants", {})
                                .get(template_id, {})
                                .get(variant["channel"], variant["active"])
                            }
                            for variant in self.cosmetic_variants.get(
                                template_id, []
                            )
                        ],
                        "favorite": False
                    },
                    "quantity": 1
                } for template_id in self.cosmetics
            }
            items.update(quests)
        elif profile_id == "common_core":
            items = {
                template_id: {
                    "templateId": template_id,
                    "attributes": {
                        "item_seen": True
                    },
                    "quantity": 1
                }
                for template_id in (
                        self.banners + self.banner_colors
                )
            }

            items["Currency:MtxPurchased"] = {
                "templateId": "Currency:MtxPurchased",
                "attributes": {
                    "platform": "EpicPC"
                },
                "quantity": 2800
            }

            attributes["current_mtx_platform"] = "EpicPC"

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

    async def fetch_leaderboards(self, playlist: str) -> list:
        async with self.session.request(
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
        self.cached_display_names.update({
            entry["user_id"]: entry["username"]
            for entry in entries
        })
        return entries

    async def _log_request(
        self,
        request: sanic.request.Request,
        response: sanic.response.HTTPResponse
    ) -> None:
        print(f"[{response.status}] {request.method}: {request.url}")

    async def _error_handle_404s(
        self,
        request: sanic.request.Request,
        exception: Exception
    ) -> sanic.response.HTTPResponse:
        return sanic.response.empty(status=404)

    async def _route_token(
        self,
        request: sanic.request.Request
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": [
                "/account/api/oauth/token",
                "/account/api/oauth/verify"
            ],
            "methods": ["GET", "POST"]
        }
        """

        username = self.username
        account_id = self.account_id

        self.cached_display_names[account_id] = username

        return sanic.response.json(
            {
                "access_token": account_id,
                "expires_in": 28800,
                "expires_at": to_fortnite_iso(
                    datetime.datetime.now() + datetime.timedelta(hours=8)
                ),
                "token_type": "bearer",
                "refresh_token": account_id,
                "refresh_expires": 86400,
                "refresh_expires_at": to_fortnite_iso(
                    datetime.datetime.now() + datetime.timedelta(hours=24)
                ),
                "account_id": account_id,
                "client_id": "CLIENT_ID",
                "internal_client": True,
                "client_service": "fortnite",
                "displayName": self.cached_display_names.get(
                    account_id,
                    self.config["displayName"]
                ),
                "app": "fortnite",
                "in_app_id": account_id,
                "device_id": "DEVICE_ID"
            },
            status=200
        )

    async def _route_waiting_room(
        self,
        request: sanic.request.Request
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": ["/waitingroom/api/waitingroom"],
            "methods": ["GET"]
        }
        """
        return sanic.response.empty(status=204)

    async def _route_kill_token(
        self,
        request: sanic.request.Request
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": ["/account/api/oauth/sessions/kill"],
            "methods": ["DELETE"]
        }
        """
        return sanic.response.empty(status=204)

    async def _route_account_lookup(
        self,
        request: sanic.request.Request,
        account_id: str
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": ["/account/api/public/account/<account_id>"],
            "methods": ["GET"]
        }
        """
        return sanic.response.json(
            {
                "id": account_id,
                "displayName": self.cached_display_names.get(
                    account_id,
                    self.config["displayName"]
                ),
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

    async def _route_external_auths(
        self,
        request: sanic.request.Request,
        account_id: str
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": [
                "/account/api/public/account/<account_id>/externalAuths"
            ],
            "methods": ["GET"]
        }
        """
        return sanic.response.json(
            [],
            status=200
        )

    async def _route_platform_check(
        self,
        request: sanic.request.Request,
        account_id: str
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": [
                "/fortnite/api/game/v2/tryPlayOnPlatform/account/<account_id>"
            ],
            "methods": ["POST"]
        }
        """
        return sanic.response.text(
            "true",
            status=200
        )

    async def _route_server_status(
        self,
        request: sanic.request.Request
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": ["/lightswitch/api/service/bulk/status"],
            "methods": ["GET"]
        }
        """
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

    async def _route_enabled_features(
        self,
        request: sanic.request.Request
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": ["/fortnite/api/game/v2/enabled_features"],
            "methods": ["GET"]
        }
        """
        return sanic.response.json(
            [],
            status=200
        )

    async def _route_cloudstorage(
        self,
        request: sanic.request.Request,
        account_id: str
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": ["/fortnite/api/cloudstorage/user/<account_id>"],
            "methods": ["GET"]
        }
        """
        directory = f"cache/{self.account_id}/{get_build(request)}"
        files = []

        if os.path.isdir(directory):
            for file_name in os.listdir(directory):
                if file_name == "locker.json":
                    continue

                with open(f"{directory}/{file_name}", "rb") as file:
                    data = file.read()

                files.append({
                    "uniqueFilename": file_name,
                    "filename": file_name,
                    "hash": hashlib.sha1(data).hexdigest(),
                    "hash256": hashlib.sha256(data).hexdigest(),
                    "length": len(data),
                    "contentType": "application/octet-stream",
                    "uploaded": datetime.datetime.fromtimestamp(
                        os.path.getmtime(f"{directory}/{file_name}"),
                        datetime.timezone.utc
                    ).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                    "storageType": "S3",
                    "accountId": account_id,
                    "doNotCache": False
                })

        return sanic.response.json(
            files,
            status=200
        )

    async def _route_version_check(
        self,
        request: sanic.request.Request,
        platform: str = None
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": [
                "/fortnite/api/versioncheck",
                "/fortnite/api/v2/versioncheck/<platform>"
            ],
            "methods": ["GET"]
        }
        """
        return sanic.response.json(
            {
                "type": "NO_UPDATE"
            },
            status=200
        )

    async def _route_cloudstorage_system(
        self,
        request: sanic.request.Request
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": ["/fortnite/api/cloudstorage/system"],
            "methods": ["GET"]
        }
        """
        return sanic.response.json(
            [
                {
                    "uniqueFilename": "DefaultGame.ini",
                    "filename": "DefaultGame.ini",
                    "hash": hashlib.sha1(self.hotfix).hexdigest(),
                    "hash256": hashlib.sha256(self.hotfix).hexdigest(),
                    "length": len(self.hotfix),
                    "contentType": "application/octet-stream",
                    "uploaded": to_fortnite_iso(datetime.datetime.now()),
                    "storageType": "S3",
                    "doNotCache": False
                }
            ],
            status=200
        )

    async def _route_world_info(
        self,
        request: sanic.request.Request
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": ["/fortnite/api/game/v2/world/info"],
            "methods": ["GET"]
        }
        """
        return sanic.response.json(
            {},
            status=200
        )

    async def _route_find_player(
        self,
        request: sanic.request.Request,
        account_id: str
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": [
                "/fortnite/api/matchmaking/session/findPlayer/<account_id>"
            ],
            "methods": ["GET"]
        }
        """
        return sanic.response.json(
            [],
            status=200
        )

    async def _route_stats(
        self,
        request: sanic.request.Request,
        account_id: str,
        window_id: str
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": [
                "/fortnite/api/stats/accountId/<account_id>/bulk/window/<window_id>"
            ],
            "methods": ["GET"]
        }
        """
        async with self.session.request(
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

    async def _route_cloudstorage_file(
        self,
        request: sanic.request.Request,
        account_id: str,
        file_name: str
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": [
                "/fortnite/api/cloudstorage/user/<account_id>/<file_name>"
            ],
            "methods": ["GET", "PUT"]
        }
        """
        directory = f"cache/{self.account_id}/{get_build(request)}"

        if request.method == "PUT":
            os.makedirs(directory, exist_ok=True)

            with open(f"{directory}/{file_name}", "wb") as file:
                file.write(request.body)

            return sanic.response.empty(status=204)

        if not os.path.isfile(f"{directory}/{file_name}"):
            raise sanic.exceptions.NotFound()

        with open(f"{directory}/{file_name}", "rb") as file:
            return sanic.response.raw(
                file.read(),
                status=200,
                content_type="application/octet-stream"
            )

    async def _route_get_friends(
        self,
        request: sanic.request.Request,
        account_id: str
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": ["/friends/api/public/friends/<account_id>"],
            "methods": ["PUT"]
        }
        """
        return sanic.response.json(
            [],
            status=200
        )

    async def _route_get_block_list(
        self,
        request: sanic.request.Request,
        account_id: str
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": ["/friends/api/public/blocklist/<account_id>"],
            "methods": ["GET"]
        }
        """
        return sanic.response.json(
            [],
            status=200
        )

    async def _route_get_recent_players(
        self,
        request: sanic.request.Request,
        account_id: str
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": [
                "/friends/api/public/list/fortnite/<account_id>/recentPlayers"
            ],
            "methods": ["GET"]
        }
        """
        return sanic.response.json(
            [],
            status=200
        )

    async def _route_sso_domains(
        self,
        request: sanic.request.Request
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": ["/account/api/epicdomains/ssodomains"],
            "methods": ["GET"]
        }
        """
        return sanic.response.json(
            [
                "unrealengine.com",
                "unrealtournament.com",
                "fortnite.com",
                "epicgames.com"
            ],
            status=200
        )

    async def _route_calendar(
        self,
        request: sanic.request.Request
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": ["/fortnite/api/calendar/v1/timeline"],
            "methods": ["GET"]
        }
        """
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
        season_end = to_fortnite_iso(now + datetime.timedelta(days=82))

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
                            "activeSince": "2019-12-31T23:59:59.999Z",
                            "seasonEnd": season_end,
                            "seasonDisplayedEnd": season_end,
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

    async def _route_gameserver_forward(
        self,
        request: sanic.request.Request,
        **kwargs: str
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": [
                "/fortnite/api/game/v2/matchmakingservice/ticket/player/<account_id>",
                "/fortnite/api/matchmaking/session/<session_id>",
                "/fortnite/api/matchmaking/session/<session_id>/join",
                "/fortnite/api/game/v2/matchmaking/account/<account_id>/session/<session_id>"
            ],
            "methods": ["GET", "POST"]
        }
        """
        query_string = request.query_string
        if "/ticket/" in request.path:
            query_string += "&locker=" + urllib.parse.quote(
                json.dumps(self.get_locker(
                    kwargs["account_id"],
                    get_build(request)
                ))
            )

        async with self.session.request(
            method=request.method,
            url=f"http://{self.config['game_server']}{request.path}",
            params=query_string,
            data=request.body
        ) as response:
            return sanic.response.raw(
                await response.read(),
                status=response.status,
                content_type=response.content_type
            )

    async def _route_catalog(
        self,
        request: sanic.request.Request
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": ["/fortnite/api/storefront/v2/catalog"],
            "methods": ["GET"]
        }
        """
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

    async def _route_leaderboard_cohort(
        self,
        request: sanic.request.Request,
        account_id: str
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": [
                "/fortnite/api/game/v2/leaderboards/cohort/<account_id>"
            ],
            "methods": ["GET"]
        }
        """
        return sanic.response.json(
            {
                "accountId": account_id,
                "cohortAccounts": [account_id],
                "expiresAt": "2099-12-31T00:00:00.000Z",
                "playlist": request.args.get("playlist", "pc_m0_p2")
            },
            status=200
        )

    async def _route_leaderboard(
        self,
        request: sanic.request.Request,
        type_id: str,
        stat_name: str,
        window_id: str
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": [
                "/fortnite/api/leaderboards/type/<type_id>/stat/<stat_name>/window/<window_id>"
            ],
            "methods": ["POST"]
        }
        """
        entries = []

        if type_id == "global" and stat_name.startswith("br_placetop1_"):
            page = int(request.args.get("pageNumber", 0))
            per_page = int(request.args.get("itemsPerPage", 50))
            entries = await self.fetch_leaderboards(
                stat_name[len("br_placetop1_"):]
            )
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

    async def _route_account_bulk_lookup(
        self,
        request: sanic.request.Request
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": ["/account/api/public/account"],
            "methods": ["GET"]
        }
        """
        return sanic.response.json(
            [
                {
                    "id": account_id,
                    "displayName": self.cached_display_names.get(
                        account_id,
                        self.config["displayName"]
                    ),
                    "externalAuths": {}
                } for account_id in request.args.getlist("accountId", [])
            ],
            status=200
        )

    async def _route_server_commands(
        self,
        request: sanic.request.Request,
        account_id: str,
        command: str
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": [
                "/fortnite/api/game/v2/profile/<account_id>/dedicated_server/<command>"
            ],
            "methods": ["POST"]
        }
        """
        return sanic.response.json(
            self.profile_response(
                account_id,
                request.args.get("profileId", "athena"),
                get_build(request)
            ),
            status=200
        )

    async def _route_keychain(
        self,
        request: sanic.request.Request,
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": ["/fortnite/api/storefront/v2/keychain"],
            "methods": ["GET"]
        }
        """
        return sanic.response.json(
            ["74AF07F9A2908BB2C32C9B07BC998560:V0Oqo/JGdPq3K1fX3JQRzwjCQMK7bV4QoyqQQFsIf0k=:Glider_ID_158_Hairy"],
            status=200
        )

    async def _route_news(
        self,
        request: sanic.request.Request
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": ["/content/api/pages/fortnite-game"],
            "methods": ["GET"]
        }
        """
        news = {
            "message": {
                "title": "Run and Gun, Minigun Update!",
                "body": (
                    "Thanks for playing during early access. Here’s something "
                    "to show you our appreciation!\n\n"
                    "Battle Royale: 20 Battle Stars\n"
                    "Save the World: 1600 Seasonal Gold\n\n"
                    "Battle Royale:\n\n"
                    "Can you handle the power?! The Minigun is in game and "
                    "ready to rock! Mow down enemies and structures like "
                    "never before.\n\n"
                    "SAVE THE WORLD:\n\n"
                    "Cozy Campfire - Group AOE Based trap to heal you and "
                    "your allies... Defenders too!\n\n"
                    "Context Sensitive Menus - Making it easier to take "
                    "action on your menus.\n\n"
                    "Expedition Improvements - No more running out of people."
                )
            }
        }

        return sanic.response.json(
            {
                "loginmessage": {
                    "loginmessage": news
                },
                "survivalmessage": {
                    "overrideablemessage": news
                },
                "battleRoyaleNews": {
                    "news": {
                        "message": {
                            "title": "Fortnite Battle Royale",
                            "body": (
                                "On September 26, Fortnite Battle Royale will "
                                "be available free for everyone. We'll also "
                                "be adding support for squads that day! For "
                                "more information go to fortnite.com/news"
                                "\n\n"
                                "Reminder, in solo play, teaming is unfair to "
                                "other players and considered a bannable "
                                "offense."
                            )
                        }
                    }
                }
            },
            status=200
        )

    async def _route_hotfix(
        self,
        request: sanic.request.Request
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": ["/fortnite/api/cloudstorage/system/DefaultGame.ini"],
            "methods": ["GET"]
        }
        """
        return sanic.response.raw(
            self.hotfix,
            status=200,
            content_type="application/octet-stream"
        )

    async def _route_commands(
        self,
        request: sanic.request.Request,
        account_id: str,
        command: str
    ) -> sanic.response.HTTPResponse:
        """
        {
            "endpoints": [
                "/fortnite/api/game/v2/profile/<account_id>/client/<command>"
            ],
            "methods": ["POST"]
        }
        """
        print(request.args)
        print(request.json)

        try:
            version = request.headers.get("User-Agent", "").split("-")[1]
            season = int(version.split(".")[0])
        except (IndexError, ValueError):
            season = 1

        build = get_build(request)

        if command == "EquipBattleRoyaleCustomization":
            locker = self.get_locker(account_id, build)
            name = f"favorite_{request.json['slotName'].lower()}"

            if name == "favorite_dance":
                index = request.json.get("indexWithinSlot", 0)
                locker["favorites"][name][index] = request.json["itemToSlot"]
            else:
                locker["favorites"][name] = request.json["itemToSlot"]

            item_id = request.json.get("itemToSlot", "")
            variant_updates = request.json.get("variantUpdates") or []

            item_id = next(
                (
                    key for key in self.cosmetic_variants
                    if key.lower() == item_id.lower()
                ),
                item_id
            )

            variants_changed = False

            if item_id and variant_updates:
                saved_variants = locker.setdefault(
                    "variants", {}
                ).setdefault(item_id, {})

                for update in variant_updates:
                    channel = update.get("channel", "")
                    active = update.get("active", "")

                    for variant in self.cosmetic_variants.get(item_id, []):
                        if variant["channel"].lower() != channel.lower():
                            continue

                        for tag in variant["owned"]:
                            if tag.lower() == active.lower():
                                saved_variants[variant["channel"]] = tag
                                variants_changed = True
                                break

            locker["revision"] += 1

            os.makedirs(
                f"cache/{self.account_id}/{build}",
                exist_ok=True
            )

            with open(
                f"cache/{self.account_id}/{build}/locker.json",
                "w"
            ) as file:
                json.dump(locker, file, indent=4)

            changes = [
                {
                    "changeType": "statModified",
                    "name": name,
                    "value": locker["favorites"][name]
                }
            ]

            if variants_changed:
                changes.append({
                    "changeType": "itemAttrChanged",
                    "itemId": item_id,
                    "attributeName": "variants",
                    "attributeValue": [
                        {
                            **variant,
                            "active": locker.get("variants", {})
                            .get(item_id, {})
                            .get(variant["channel"], variant["active"])
                        }
                        for variant in self.cosmetic_variants.get(
                            item_id, []
                        )
                    ]
                })

            return sanic.response.json(
                {
                    "profileRevision": locker["revision"],
                    "profileId": "athena",
                    "profileChangesBaseRevision": locker["revision"] - 1,
                    "profileChanges": changes,
                    "profileCommandRevision": locker["revision"],
                    "serverTime": to_fortnite_iso(datetime.datetime.now()),
                    "responseVersion": 1
                },
                status=200
            )
        if command == "SetBattleRoyaleBanner":
            locker = self.get_locker(account_id, build)

            locker["favorites"]["banner_icon"] = request.json[
                "homebaseBannerIconId"
            ]

            locker["favorites"]["banner_color"] = request.json[
                "homebaseBannerColorId"
            ]

            locker["revision"] += 1

            os.makedirs(
                f"cache/{self.account_id}/{build}",
                exist_ok=True
            )

            with open(
                f"cache/{self.account_id}/{build}/locker.json",
                "w"
            ) as file:
                json.dump(locker, file, indent=4)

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
                        for name in ("banner_icon", "banner_color")
                    ],
                    "profileCommandRevision": locker["revision"],
                    "serverTime": to_fortnite_iso(
                        datetime.datetime.now()
                    ),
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
            "SetMtxPlatform",
            "ClaimMfaEnabled"
        }:
            return sanic.response.json(
                self.profile_response(
                    account_id,
                    request.args['profileId'][0],
                    build,
                    season
                ),
                status=200
            )
        else:
            raise ValueError(f"Command you haven't setup: {request.url}.")

    async def register_routes(self) -> None:
        for name in dir(self):
            if not name.startswith("_route_"):
                continue

            route = getattr(self, name)
            route_info = json.loads(route.__doc__)

            for endpoint in route_info["endpoints"]:
                self.sanic_app.add_route(
                    handler=route,
                    uri=endpoint,
                    methods=route_info["methods"],
                    name=endpoint
                )

        self.sanic_app.register_middleware(self._log_request, "response")
        self.sanic_app.error_handler.add(
            sanic.exceptions.NotFound,
            self._error_handle_404s
        )

    async def start(self, port: int = 8080) -> None:
        self.session = aiohttp.ClientSession()

        async with self.session.request(
            method="GET",
            url="https://fortnite-api.com/v2/cosmetics"
        ) as response:
            data = await response.json()

        for cosmetic in data["data"]["br"]:
            template_id = (
                f"{cosmetic['type']['backendValue']}:{cosmetic['id']}"
            )

            self.cosmetics.append(template_id)

            variants = []

            for variant in cosmetic.get("variants") or []:
                owned = [
                    option["tag"]
                    for option in variant.get("options") or []
                    if option.get("tag")
                ]

                if not owned:
                    continue

                variants.append({
                    "channel": variant["channel"],
                    "active": owned[0],
                    "owned": owned
                })

            self.cosmetic_variants[template_id] = variants

        print(f"Loaded {len(self.cosmetics)} cosmetics.")

        print(
            f"Loaded {
            sum(
                len(v['owned']) for variants in self.cosmetic_variants.values() 
                for v in variants
            )} variants."
        )

        with open("banners.json", "r", encoding="utf-8") as f:
            banners = json.load(f)

        self.banners = [
            f"HomebaseBannerIcon:{banner}"
            for banner in banners["banners"]
        ]

        self.banner_colors = [
            f"HomebaseBannerColor:{color}"
            for color in banners["colors"]
        ]

        print(f"Loaded {len(self.cosmetics)} cosmetics.")
        print(f"Loaded {len(self.banners)} banners.")
        print(f"Loaded {len(self.banner_colors)} banner colours.")

        await self.register_routes()

        server = await self.sanic_app.create_server(
            port=port,
            host="0.0.0.0",
            return_asyncio_server=True,
            access_log=False
        )

        print(f"PartyServer running on port {port}.")

        await server.startup()
        await server.serve_forever()

    def run(self) -> None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(self.start())


if __name__ == "__main__":
    PartyServer().run()
