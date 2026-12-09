from __future__ import annotations

import importlib
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock
from uuid import uuid4

PROJECT_ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(
    (PROJECT_ROOT / "subsystem.json").is_file(),
    "action integration tests run in a project produced by scaffold_subsystem.py",
)
class ActionRouteTests(unittest.TestCase):
    def test_assistant_sdk_dependency_is_a_real_public_javascript_asset(self):
        response = self.client.get('/static/zhuojian-assistant.js')
        self.assertEqual(response.status_code, 200)
        self.assertIn('javascript', response.headers.get('content-type', ''))
        self.assertIn('createAssistant', response.text)
        self.assertNotIn('set-cookie', response.headers)

    @classmethod
    def setUpClass(cls):
        try:
            import jwt
            from fastapi.testclient import TestClient
        except ImportError as exc:  # pragma: no cover
            raise unittest.SkipTest("install requirements-dev.txt to run route tests") from exc

        cls.jwt = jwt
        cls.TestClient = TestClient
        cls.temporary = tempfile.TemporaryDirectory()
        temporary_root = Path(cls.temporary.name)
        cls.previous_environment = {
            key: os.environ.get(key)
            for key in (
                "ZHUOJIAN_MANIFEST_ACCESS_TOKEN",
                "ZHUOJIAN_SSO_EXCHANGE_TOKEN",
                "ZHUOJIAN_ACTION_SIGNING_SECRET",
                "ZHUOJIAN_EVENT_SIGNING_SECRET",
                "SESSION_SECRET",
                "ZHUOJIAN_ORGANIZATION_ID",
                "ZHUOJIAN_PUBLIC_ORIGIN",
                "ZHUOJIAN_SAAS_ORIGIN",
                "DATABASE_PATH",
                "FILE_STORAGE_DRIVER",
                "FILE_STORAGE_ROOT",
            )
        }
        cls.manifest_token = "zjmf_manifest-token-used-only-by-action-tests-123456789"
        cls.sso_token = "zjss_exchange-token-used-only-by-action-tests-123456789"
        cls.action_secret = "zjac_action-secret-used-only-by-action-tests-123456789"
        cls.event_secret = "zjev_event-secret-used-only-by-action-tests-123456789"
        cls.organization_id = "11111111-1111-4111-8111-111111111111"
        cls.department_id = "ops"
        cls.role_ids = ["ops-owner"]
        cls.effective_data_scope = {
            "unrestricted": False,
            "include_self": False,
            "own_only": False,
            "department_ids": [cls.department_id],
        }
        os.environ.update({
            "ZHUOJIAN_MANIFEST_ACCESS_TOKEN": cls.manifest_token,
            "ZHUOJIAN_SSO_EXCHANGE_TOKEN": cls.sso_token,
            "ZHUOJIAN_ACTION_SIGNING_SECRET": cls.action_secret,
            "ZHUOJIAN_EVENT_SIGNING_SECRET": cls.event_secret,
            "SESSION_SECRET": "session-secret-used-only-by-action-tests-123",
            "ZHUOJIAN_ORGANIZATION_ID": cls.organization_id,
            "ZHUOJIAN_PUBLIC_ORIGIN": "https://testserver",
            "ZHUOJIAN_SAAS_ORIGIN": "https://saas.test.example.com",
            "DATABASE_PATH": str(temporary_root / "subsystem.db"),
            "FILE_STORAGE_DRIVER": "local",
            "FILE_STORAGE_ROOT": str(temporary_root / "files"),
        })
        sys.path.insert(0, str(PROJECT_ROOT))
        sys.modules.pop("app", None)
        cls.application = importlib.import_module("app")
        cls.real_validate_live_session = staticmethod(cls.application.validate_live_session)
        cls.client_context = TestClient(
            cls.application.app,
            base_url="https://testserver",
            headers={"Origin": "https://testserver"},
        )
        cls.client = cls.client_context.__enter__()

        module = next(iter(cls.application.MODULES.values()))
        cls.module_key = module["moduleKey"]
        page = module["pages"][0]
        cls.page_key = page["pageKey"]
        cls.actions = {
            action["operation"]: cls.application.ACTIONS[action["actionKey"]]
            for action in module["actions"]
        }
        action_keys = [action["actionKey"] for action in module["actions"]]
        now = datetime.now(timezone.utc)
        launch_nonce = "launch_nonce_used_by_action_tests"
        code = "zjsc_" + "a" * 48
        claims = {
            "iss": "zhuojian-saas",
            "typ": "zhuojian-sso-code",
            "aud": cls.application.APP_SLUG,
            "sub": "page-action-test-user",
            "organizationId": cls.organization_id,
            "departmentId": cls.department_id,
            "departmentIds": [cls.department_id],
            "roleIds": cls.role_ids,
            "effectiveDataScope": cls.effective_data_scope,
            "moduleKey": cls.module_key,
            "pageKeys": [cls.page_key],
            "actionKeys": action_keys,
            "pageAccess": {
                cls.page_key: {
                    "actionKeys": action_keys,
                    "permissions": [
                        "view", "ai_query", "ai_create", "ai_update",
                        "ai_delete", "ai_approve", "export",
                    ],
                    "dataScopes": {
                        permission: cls.effective_data_scope
                        for permission in [
                            "view", "ai_query", "ai_create", "ai_update",
                            "ai_delete", "ai_approve", "export",
                        ]
                    },
                    "actionDataScopes": {
                        action_key: cls.effective_data_scope for action_key in action_keys
                    },
                }
            },
            "jti": uuid4().hex,
            "launchNonce": launch_nonce,
            "sessionBindingHash": "a" * 64,
            "authEpoch": 0,
            "permissions": [
                "view", "ai_query", "ai_create", "ai_update",
                "ai_delete", "ai_approve", "export",
            ],
            "iat": now.isoformat(),
            "exp": (now + timedelta(seconds=120)).isoformat(),
        }
        exchange_response = mock.Mock(
            status_code=200,
            content=b"{}",
            headers={"content-type": "application/json"},
        )
        cls.sso_claims = claims
        cls.sso_exchange_payload = {
            "application_id": "22222222-2222-4222-8222-222222222222",
            "application_slug": cls.application.APP_SLUG,
            "organization_id": cls.organization_id,
            "module_key": cls.module_key,
            "redirect": page["routePattern"],
            "launch_nonce": launch_nonce,
            "claims": claims,
        }
        exchange_response.json.return_value = cls.sso_exchange_payload
        with mock.patch.object(cls.application.httpx, "post", return_value=exchange_response):
            response = cls.client.get(
                "/api/integration/sso",
                params={
                    "code": code,
                    "redirect": page["routePattern"],
                    "launch_nonce": launch_nonce,
                },
                headers={
                    "Referer": cls.application.SAAS_ORIGIN + "/terminal",
                    "Sec-Fetch-Dest": "iframe",
                },
                follow_redirects=False,
            )
        if response.status_code != 302:
            raise AssertionError(response.text)
        if response.headers.get("location") != page["routePattern"]:
            raise AssertionError("SSO code was not removed from the redirect URL")
        cls.sso_set_cookie = response.headers.get("set-cookie", "")
        cls.live_session_patcher = mock.patch.object(
            cls.application,
            "validate_live_session",
            side_effect=lambda session, module_key, page_key, action_key=None: (
                cls.application.action_scoped_actor(session, page_key, action_key)
                if action_key
                else {
                    **session,
                    "effectiveDataScope": session["pageAccess"][page_key]["dataScopes"]["view"],
                }
            ),
        )
        cls.live_session_patcher.start()

    @classmethod
    def tearDownClass(cls):
        cls.live_session_patcher.stop()
        cls.client_context.__exit__(None, None, None)
        sys.modules.pop("app", None)
        if sys.path and sys.path[0] == str(PROJECT_ROOT):
            sys.path.pop(0)
        for key, value in cls.previous_environment.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        cls.temporary.cleanup()

    def action_body(
        self,
        operation: str,
        request_id: str,
        params: dict,
        expected_version: int | None = None,
    ) -> dict:
        return {
            "requestId": request_id,
            "moduleKey": self.module_key,
            "pageKey": self.page_key,
            "operation": operation,
            "expectedVersion": expected_version,
            "params": params,
        }

    def action_token(
        self,
        operation: str,
        request_id: str,
        params: dict,
        *,
        confirmed_at: datetime | None = None,
        confirmation_id: str | None = None,
    ) -> str:
        action = self.actions[operation]
        now = int(time.time())
        claims = {
            "iss": "zhuojian-saas",
            "typ": "zhuojian-action",
            "aud": self.application.APP_SLUG,
            "sub": "integration-action-test-user",
            "organizationId": self.organization_id,
            "departmentId": self.department_id,
            "departmentIds": [self.department_id],
            "roleIds": self.role_ids,
            "effectiveDataScope": self.effective_data_scope,
            "moduleKey": self.module_key,
            "pageKey": self.page_key,
            "actionKey": action["actionKey"],
            "operation": operation,
            "requestId": request_id,
            "permissions": ["view", self.application.required_permission(operation)],
            "iat": now,
            "exp": now + 60,
        }
        if action.get("requiresConfirmation"):
            claims.update({
                "confirmed": True,
                "confirmationId": confirmation_id or str(uuid4()),
                "confirmedBy": claims["sub"],
                "confirmedAt": (confirmed_at or datetime.now(timezone.utc)).isoformat(),
                "paramsHash": self.application.canonical_hash(params),
            })
        return self.jwt.encode(claims, self.action_secret, algorithm="HS256")

    def event_body(self, *, event_type: str = "inventory.changed.v1") -> dict:
        return {
            "deliveryId": "delivery-" + uuid4().hex,
            "sourceApplicationSlug": "inventory-source",
            "event": {
                "eventId": "event-" + uuid4().hex,
                "eventType": event_type,
                "enterpriseKey": self.application.MANIFEST["enterprise"]["key"],
                "moduleKey": "inventory",
                "entityType": "stock_item",
                "entityId": "STOCK-001",
                "occurredAt": datetime.now(timezone.utc).isoformat(),
                "payload": {"available": 3},
            },
        }

    def event_token(self, body: dict, **overrides) -> str:
        now = int(time.time())
        event = body["event"]
        claims = {
            "iss": "zhuojian-saas",
            "typ": "zhuojian-event",
            "aud": self.application.APP_SLUG,
            "organizationId": self.organization_id,
            "deliveryId": body["deliveryId"],
            "eventId": event["eventId"],
            "eventType": event["eventType"],
            "targetModuleKey": self.module_key,
            "iat": now,
            "exp": now + 60,
            **overrides,
        }
        return self.jwt.encode(claims, self.event_secret, algorithm="HS256")

    def post_event(self, body: dict, *, token: str | None = None):
        return self.client.post(
            "/api/integration/event-deliveries",
            headers={"Authorization": f"Bearer {token or self.event_token(body)}"},
            json=body,
        )

    def post_integration(
        self,
        operation: str,
        body: dict,
        *,
        token: str | None = None,
    ):
        request_id = body.get("requestId")
        params = body.get("params") if isinstance(body.get("params"), dict) else {}
        token = token or self.action_token(operation, request_id, params)
        return self.client.post(
            f"/api/integration/actions/{self.actions[operation]['actionKey']}",
            headers={"Authorization": f"Bearer {token}"},
            json=body,
        )

    def test_manifest_and_event_polling_accept_only_the_manifest_token(self):
        for path in ("/api/integration/manifest", "/api/integration/events"):
            accepted = self.client.get(
                path,
                headers={"Authorization": f"Bearer {self.manifest_token}"},
            )
            rejected = self.client.get(
                path,
                headers={"Authorization": f"Bearer {self.action_secret}"},
            )
            self.assertEqual(accepted.status_code, 200, accepted.text)
            self.assertEqual(rejected.status_code, 401, rejected.text)

    def test_workspace_records_keep_stable_department_and_do_not_borrow_other_scopes(self):
        policy = {"group": "management", "mode": "workspaces"}
        create = {**self.actions["create"], "permissionPolicy": policy}
        update = {**self.actions["update"], "permissionPolicy": policy}
        actor = {**self.sso_claims, "departmentId": "ops", "effectiveDataScope": {
            "unrestricted": False, "include_self": False, "own_only": False,
            "department_ids": ["ops", "sales"],
        }}
        created = self.application.execute_business_action(create, {"data": {"name": "workspace-owned"}}, None, actor)
        with self.application.db() as connection:
            row = connection.execute("SELECT department_id FROM records WHERE id=?", (created["id"],)).fetchone()
            self.assertEqual(row["department_id"], "ops")
        changed_home = {**actor, "departmentId": "sales"}
        self.application.execute_business_action(update, {"id": created["id"], "changes": {"name": "retained"}}, 1, changed_home)
        with self.application.db() as connection:
            row = connection.execute("SELECT department_id,version FROM records WHERE id=?", (created["id"],)).fetchone()
            self.assertEqual((row["department_id"], row["version"]), ("ops", 2))
        with self.assertRaises(self.application.HTTPException) as move:
            self.application.execute_business_action(update, {"id": created["id"], "changes": {"departmentId": "sales"}}, 2, actor)
        self.assertEqual(move.exception.status_code, 403)
        for denied in ("unknown-department", "deleted-department", "foreign-enterprise-department"):
            with self.subTest(department=denied), self.assertRaises(self.application.HTTPException) as rejected:
                self.application.execute_business_action(create, {"data": {"name": "denied", "departmentId": denied}}, None, actor)
            self.assertEqual(rejected.exception.status_code, 403)
        explicit = self.application.execute_business_action(create, {"data": {"name": "allowed", "departmentId": "sales"}}, None, actor)
        self.assertTrue(explicit["id"])
        narrow = {**actor, "effectiveDataScope": {**actor["effectiveDataScope"], "department_ids": ["sales"]}}
        with self.assertRaises(self.application.HTTPException) as outside:
            self.application.execute_business_action(update, {"id": created["id"], "changes": {"name": "no-borrowing"}}, 2, narrow)
        self.assertEqual(outside.exception.status_code, 403)
        no_target = {**actor, "departmentId": None, "effectiveDataScope": {**actor["effectiveDataScope"], "department_ids": []}}
        with self.assertRaises(self.application.HTTPException):
            self.application.execute_business_action(create, {"data": {"name": "no-default"}}, None, no_target)
        for flag in ("unrestricted", "include_self", "own_only"):
            with self.subTest(scope_flag=flag), self.assertRaises(self.application.HTTPException) as broad:
                self.application.execute_business_action(create, {"data": {"name": "wrong-global-scope", "departmentId": "other"}}, None,
                    {**actor, "effectiveDataScope": {**actor["effectiveDataScope"], flag: True}})
            self.assertEqual(broad.exception.status_code, 403)

    def test_export_returns_one_frozen_opaque_dataset_without_creating_files(self):
        batch = "export-" + uuid4().hex
        for index in range(3):
            request_id = uuid4().hex
            created = self.post_integration(
                "create",
                self.action_body(
                    "create",
                    request_id,
                    {
                        "id": uuid4().hex,
                        "data": {"name": f"记录 {index}", "batch": batch},
                    },
                ),
            )
            self.assertEqual(created.status_code, 200, created.text)

        storage_root = Path(os.environ["FILE_STORAGE_ROOT"])
        before_files = sorted(
            str(path.relative_to(storage_root))
            for path in storage_root.rglob("*")
            if path.is_file()
        ) if storage_root.exists() else []
        first_id = uuid4().hex
        first = self.post_integration(
            "export",
            self.action_body(
                "export",
                first_id,
                {"filters": {"batch": batch}, "limit": 2},
            ),
        )
        self.assertEqual(first.status_code, 200, first.text)
        first_page = first.json()
        self.assertEqual(first_page["rowCount"], 3)
        self.assertEqual(len(first_page["rows"]), 2)
        self.assertTrue(first_page["snapshotId"])
        self.assertTrue(first_page["nextCursor"])
        self.assertNotIn("/", first_page["nextCursor"])

        second_params = {
            "filters": {"batch": batch},
            "limit": 2,
            "snapshotId": first_page["snapshotId"],
            "nextCursor": first_page["nextCursor"],
        }
        second_id = uuid4().hex
        second = self.post_integration(
            "export",
            self.action_body("export", second_id, second_params),
        )
        self.assertEqual(second.status_code, 200, second.text)
        second_page = second.json()
        self.assertEqual(second_page["snapshotId"], first_page["snapshotId"])
        self.assertEqual(second_page["snapshotAt"], first_page["snapshotAt"])
        self.assertEqual(len(second_page["rows"]), 1)
        self.assertIsNone(second_page["nextCursor"])
        self.assertEqual(
            {row["name"] for row in [*first_page["rows"], *second_page["rows"]]},
            {"记录 0", "记录 1", "记录 2"},
        )
        after_files = sorted(
            str(path.relative_to(storage_root))
            for path in storage_root.rglob("*")
            if path.is_file()
        ) if storage_root.exists() else []
        self.assertEqual(after_files, before_files)

    def test_sso_exchange_uses_fixed_url_and_dedicated_bearer(self):
        payload = json.loads(json.dumps(self.sso_exchange_payload))
        nonce = "different_launch_nonce_for_binding_test"
        payload["launch_nonce"] = "attacker_nonce_that_must_not_be_accepted"
        response_from_saas = mock.Mock(
            status_code=200,
            content=b"{}",
            headers={"content-type": "application/json"},
        )
        response_from_saas.json.return_value = payload

        with mock.patch.object(
            self.application.httpx, "post", return_value=response_from_saas
        ) as post:
            response = self.client.get(
                "/api/integration/sso",
                params={
                    "code": "zjsc_" + "c" * 48,
                    "redirect": payload["redirect"],
                    "launch_nonce": nonce,
                },
                headers={
                    "Referer": self.application.SAAS_ORIGIN + "/terminal",
                    "Sec-Fetch-Dest": "iframe",
                },
                follow_redirects=False,
            )

        self.assertEqual(response.status_code, 403, response.text)
        self.assertEqual(post.call_args.args[0], self.application.SSO_EXCHANGE_URL)
        self.assertEqual(
            post.call_args.kwargs["headers"]["Authorization"],
            f"Bearer {self.sso_token}",
        )
        self.assertEqual(post.call_args.kwargs["json"]["launch_nonce"], nonce)
        self.assertFalse(post.call_args.kwargs["follow_redirects"])
        self.assertFalse(post.call_args.kwargs["trust_env"])

    def test_sso_uses_small_partitioned_server_side_cookie_and_requires_saas_navigation(self):
        self.assertIn("SameSite=None", self.sso_set_cookie)
        self.assertIn("Partitioned", self.sso_set_cookie)
        self.assertIn("HttpOnly", self.sso_set_cookie)
        self.assertLess(len(self.sso_set_cookie), 1024)
        with closing(sqlite3.connect(os.environ["DATABASE_PATH"])) as connection:
            stored = connection.execute("SELECT data FROM browser_sessions").fetchone()
        self.assertIsNotNone(stored)
        self.assertIn("pageAccess", json.loads(stored[0]))

        response = self.client.get(
            "/api/integration/sso",
            params={
                "code": "zjsc_" + "n" * 48,
                "redirect": self.sso_exchange_payload["redirect"],
                "launch_nonce": self.sso_exchange_payload["launch_nonce"],
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 403, response.text)

    def test_sso_exchange_rejects_claims_over_120_seconds(self):
        payload = json.loads(json.dumps(self.sso_exchange_payload))
        now = datetime.now(timezone.utc)
        payload["claims"]["iat"] = now.isoformat()
        payload["claims"]["exp"] = (now + timedelta(seconds=121)).isoformat()
        response_from_saas = mock.Mock(
            status_code=200,
            content=b"{}",
            headers={"content-type": "application/json"},
        )
        response_from_saas.json.return_value = payload
        with mock.patch.object(
            self.application.httpx, "post", return_value=response_from_saas
        ):
            response = self.client.get(
                "/api/integration/sso",
                params={
                    "code": "zjsc_" + "d" * 48,
                    "redirect": payload["redirect"],
                    "launch_nonce": payload["launch_nonce"],
                },
                headers={
                    "Referer": self.application.SAAS_ORIGIN + "/terminal",
                    "Sec-Fetch-Dest": "iframe",
                },
                follow_redirects=False,
            )

        self.assertEqual(response.status_code, 401, response.text)

    def test_request_id_schema_and_payload_binding_are_enforced(self):
        bad_body = self.action_body(
            "create", "bad/id", {"id": uuid4().hex, "data": {}}
        )
        bad = self.post_integration("create", bad_body)
        self.assertEqual(bad.status_code, 422, bad.text)

        request_id = uuid4().hex
        record_id = uuid4().hex
        body = self.action_body(
            "create", request_id, {"id": record_id, "data": {"name": "first"}}
        )
        created = self.post_integration("create", body)
        self.assertEqual(created.status_code, 200, created.text)

        changed = self.action_body(
            "create", request_id, {"id": record_id, "data": {"name": "changed"}}
        )
        rebound = self.post_integration("create", changed)
        self.assertEqual(rebound.status_code, 409, rebound.text)

    def test_business_action_ignores_legacy_ai_flag(self):
        action = self.actions["query"]
        previous = dict(action)
        try:
            for flag in (False, True, None):
                with self.subTest(flag=flag):
                    if flag is None:
                        action.pop("aiEnabled", None)
                    else:
                        action["aiEnabled"] = flag
                    body = self.action_body("query", uuid4().hex, {})
                    response = self.post_integration("query", body)
                    self.assertEqual(response.status_code, 200, response.text)
        finally:
            action.clear()
            action.update(previous)

    def test_role_scope_and_dynamic_action_parameter_shapes_are_enforced(self):
        denied = self.post_integration(
            "create",
            self.action_body(
                "create",
                uuid4().hex,
                {"data": {"name": "outside", "departmentId": "finance"}},
            ),
        )
        self.assertEqual(denied.status_code, 403, denied.text)

        record_id = uuid4().hex
        created = self.post_integration(
            "create",
            self.action_body(
                "create",
                uuid4().hex,
                {"id": record_id, "data": {"name": "inside"}},
            ),
        )
        self.assertEqual(created.status_code, 200, created.text)

        changed = self.post_integration(
            "update",
            self.action_body(
                "update",
                uuid4().hex,
                {"id": record_id, "changes": {"name": "updated"}},
                expected_version=1,
            ),
        )
        self.assertEqual(changed.status_code, 200, changed.text)
        self.assertEqual(changed.json()["version"], 2)

        malformed = self.post_integration(
            "update",
            self.action_body(
                "update",
                uuid4().hex,
                {"id": record_id, "name": "flat-shape-is-not-v2.4"},
                expected_version=2,
            ),
        )
        self.assertEqual(malformed.status_code, 422, malformed.text)

        with closing(sqlite3.connect(os.environ["DATABASE_PATH"])) as connection:
            row = connection.execute(
                "SELECT data,department_id,created_by,version FROM records WHERE id=?",
                (record_id,),
            ).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(json.loads(row[0])["name"], "updated")
        self.assertEqual(row[1], self.department_id)
        self.assertEqual(row[2], "integration-action-test-user")
        self.assertEqual(row[3], 2)

    def test_page_action_uses_its_own_scope_not_the_broader_view_scope(self):
        session = json.loads(json.dumps(self.sso_claims))
        session["effectiveDataScope"] = {
            "unrestricted": True,
            "include_self": False,
            "own_only": False,
            "department_ids": [],
        }
        delete_key = self.actions["delete"]["actionKey"]
        session["pageAccess"][self.page_key]["actionDataScopes"][delete_key] = {
            "unrestricted": False,
            "include_self": True,
            "own_only": True,
            "department_ids": [],
        }

        actor = self.application.action_scoped_actor(session, self.page_key, delete_key)
        with self.assertRaises(self.application.HTTPException) as raised:
            self.application.require_record_scope(actor, "finance", "another-user")
        self.assertEqual(raised.exception.status_code, 403)

    def directory_actor(self):
        return {**self.sso_claims, "sub": "33333333-3333-4333-8333-333333333333",
                "applicationId": self.sso_exchange_payload["application_id"]}

    def directory_response(self, *, resolve=False):
        payload = {
            "organization_id": self.organization_id,
            "application_id": self.sso_exchange_payload["application_id"],
            "module_key": self.module_key, "page_key": self.page_key,
            "action_key": self.actions["create"]["actionKey"],
            "employees": [{"user_id": "44444444-4444-4444-8444-444444444444",
                           "username": "member", "display_name": None}],
        }
        if not resolve:
            payload.update(has_more=False, next_offset=None)
        return payload

    def call_directory(self, payload, *, status=200, actor=None, **parameters):
        response = mock.Mock(status_code=status, content=b"{}", headers={"content-type": "application/json"})
        response.json.return_value = payload
        action = self.actions["create"]
        with mock.patch.dict(action, {"employeeDirectory": True}), mock.patch.object(
            self.application.httpx, "post", return_value=response,
        ) as transport:
            result = self.application.platform_employee_directory(
                actor if actor is not None else self.directory_actor(),
                self.module_key, self.page_key, action["actionKey"], **parameters,
            )
        return result, transport

    def test_directory_search_and_resolve_use_trusted_context_and_fixed_transport(self):
        payload = self.directory_response()
        result, transport = self.call_directory(payload, query="member", offset=0, limit=20)
        self.assertEqual(result, payload)
        request = transport.call_args
        self.assertEqual(request.args, (self.application.SAAS_ORIGIN + "/api/v1/subsystem-sso/employees/search",))
        self.assertEqual(request.kwargs["headers"]["Authorization"], "Bearer " + self.sso_token)
        self.assertFalse(request.kwargs["follow_redirects"])
        self.assertFalse(request.kwargs["trust_env"])
        self.assertEqual(request.kwargs["json"], {
            "user_id": self.directory_actor()["sub"], "auth_epoch": 0,
            "module_key": self.module_key, "page_key": self.page_key,
            "action_key": self.actions["create"]["actionKey"], "query": "member", "offset": 0, "limit": 20,
        })
        employee_id = payload["employees"][0]["user_id"]
        resolved, transport = self.call_directory(self.directory_response(resolve=True), user_ids=[employee_id])
        self.assertEqual(resolved["employees"][0]["user_id"], employee_id)
        self.assertTrue(transport.call_args.args[0].endswith("/resolve"))
        self.assertEqual(transport.call_args.kwargs["json"]["user_ids"], [employee_id])

    def test_directory_ui_search_uses_its_own_sso_session_and_rechecks_revocation(self):
        from fastapi.testclient import TestClient

        payload = json.loads(json.dumps(self.sso_exchange_payload))
        payload["claims"]["sub"] = self.directory_actor()["sub"]
        response = mock.Mock(status_code=200, content=b"{}", headers={"content-type": "application/json"})
        action = self.actions["create"]
        with TestClient(self.application.app, base_url="https://testserver", headers={"Origin": "https://testserver"}) as client:
            response.json.return_value = payload
            with mock.patch.object(self.application.httpx, "post", return_value=response):
                opened = client.get("/api/integration/sso", params={
                    "code": "zjsc_" + "e" * 48, "redirect": payload["redirect"], "launch_nonce": payload["launch_nonce"],
                }, headers={"Referer": self.application.SAAS_ORIGIN + "/terminal", "Sec-Fetch-Dest": "iframe"}, follow_redirects=False)
            self.assertEqual(opened.status_code, 302, opened.text)
            response.json.return_value = self.directory_response()
            with mock.patch.dict(action, {"employeeDirectory": True}), mock.patch.object(
                self.application.httpx, "post", return_value=response,
            ) as transport:
                body = {"moduleKey": self.module_key, "pageKey": self.page_key, "actionKey": action["actionKey"]}
                found = client.post("/api/ui/employees/search", json=body)
                self.assertEqual(found.status_code, 200, found.text)
                self.assertEqual(transport.call_args.kwargs["json"]["user_id"], payload["claims"]["sub"])
                response.status_code = 403
                denied = client.post("/api/ui/employees/search", json=body)
                self.assertEqual(denied.status_code, 403, denied.text)

    def test_directory_rejects_unbound_identity_invalid_parameters_and_disabled_action(self):
        actor = self.directory_actor()
        for field in ("applicationId", "authEpoch", "sub"):
            missing = {key: value for key, value in actor.items() if key != field}
            with self.subTest(field=field), self.assertRaises(self.application.HTTPException) as caught:
                self.call_directory({}, actor=missing)
            self.assertEqual(caught.exception.status_code, 401)
        for parameters in ({"user_ids": []}, {"user_ids": ["not-a-uuid"]},
                           {"user_ids": [actor["sub"], actor["sub"]]}, {"limit": True},
                           {"limit": 51}, {"offset": -1}, {"query": "x" * 101}):
            with self.subTest(parameters=parameters), self.assertRaises(self.application.HTTPException) as caught:
                self.call_directory({}, **parameters)
            self.assertEqual(caught.exception.status_code, 422)
        with mock.patch.object(self.application.httpx, "post") as transport:
            with self.assertRaises(self.application.HTTPException) as caught:
                self.application.platform_employee_directory(
                    actor, self.module_key, self.page_key, self.actions["create"]["actionKey"],
                )
            self.assertEqual(caught.exception.status_code, 403)
            transport.assert_not_called()
        response = self.client.post("/api/ui/employees/search", json={
            "moduleKey": self.module_key, "pageKey": self.page_key,
            "actionKey": self.actions["create"]["actionKey"], "user_id": actor["sub"],
        })
        self.assertEqual(response.status_code, 422)

    def test_directory_rejects_cross_context_partial_duplicate_and_extra_resolutions(self):
        original = self.directory_response(resolve=True)
        employee_id = original["employees"][0]["user_id"]
        cases = []
        for field in ("organization_id", "application_id", "module_key", "page_key", "action_key"):
            cases.append({**original, field: "another-context"})
        cases.extend([
            {**original, "employees": []},
            {**original, "employees": original["employees"] * 2},
            {**original, "employees": [*original["employees"], {
                "user_id": self.directory_actor()["sub"], "username": "extra", "display_name": "same name",
            }]},
            {**original, "employees": [{**original["employees"][0], "user_id": "legacy-name"}]},
        ])
        for payload in cases:
            with self.subTest(payload=payload), self.assertRaises(self.application.HTTPException) as caught:
                self.call_directory(payload, user_ids=[employee_id])
            self.assertEqual(caught.exception.status_code, 503)
        for status in (401, 403, 404, 429, 500, 302):
            with self.subTest(status=status), self.assertRaises(self.application.HTTPException) as caught:
                self.call_directory(original, status=status, user_ids=[employee_id])
            self.assertEqual(caught.exception.status_code, status if status in {401, 403, 404} else 503)

    def test_optional_name_never_changes_created_by_or_sso_identity(self):
        for display_name in (None, "", "same name"):
            payload = json.loads(json.dumps(self.sso_exchange_payload))
            payload["claims"]["displayName"] = display_name
            actor = self.application.validate_sso_exchange(
                payload, payload["redirect"], payload["launch_nonce"],
            )
            self.assertEqual(actor["sub"], self.sso_claims["sub"])
            self.assertEqual(actor["applicationId"], payload["application_id"])
            self.assertEqual(actor["displayName"], display_name or None)
        record_id = uuid4().hex
        response = self.client.post(
            "/api/ui/actions/" + self.actions["create"]["actionKey"],
            json=self.action_body("create", uuid4().hex, {"id": record_id, "data": {
                "name": "", "userId": "forged-user", "displayName": "someone else",
            }}),
        )
        self.assertEqual(response.status_code, 200, response.text)
        with closing(sqlite3.connect(os.environ["DATABASE_PATH"])) as connection:
            owner = connection.execute("SELECT created_by FROM records WHERE id=?", (record_id,)).fetchone()[0]
        self.assertEqual(owner, self.sso_claims["sub"])

    @contextmanager
    def identity_client(self, *, display_name=None, authenticated=True, referring_origin=None):
        """Use real SSO/session handling; only the remote SaaS transport is simulated."""
        with self.TestClient(
            self.application.app, base_url="https://testserver",
            headers={"Origin": "https://testserver"},
        ) as client:
            claims = json.loads(json.dumps(self.sso_claims))
            claims.update({
                "sub": str(uuid4()), "jti": uuid4().hex,
                "launchNonce": uuid4().hex, "displayName": display_name,
                "iat": datetime.now(timezone.utc).isoformat(),
                "exp": (datetime.now(timezone.utc) + timedelta(seconds=90)).isoformat(),
            })
            own_scope = {
                "unrestricted": False, "include_self": True,
                "own_only": True, "department_ids": [],
            }
            claims["effectiveDataScope"] = own_scope
            access = claims["pageAccess"][self.page_key]
            access["dataScopes"] = {key: own_scope for key in access["dataScopes"]}
            access["actionDataScopes"] = {key: own_scope for key in access["actionDataScopes"]}
            if authenticated:
                payload = {
                    **self.sso_exchange_payload, "claims": claims,
                    "launch_nonce": claims["launchNonce"],
                }
                remote = mock.Mock(status_code=200, content=b"{}", headers={
                    "content-type": "application/json",
                })
                remote.json.return_value = payload
                with mock.patch.object(self.application.httpx, "post", return_value=remote):
                    response = client.get("/api/integration/sso", params={
                        "code": "zjsc_" + uuid4().hex + uuid4().hex,
                        "redirect": payload["redirect"],
                        "launch_nonce": payload["launch_nonce"],
                    }, headers={
                        "Referer": (referring_origin or self.application.SAAS_ORIGIN) + "/terminal",
                        "Sec-Fetch-Dest": "iframe",
                    }, follow_redirects=False)
                self.assertEqual(response.status_code, 302, response.text)
                self.assertTrue(client.cookies.get("zjsid"))
            with mock.patch.object(
                self.application, "validate_live_session", self.real_validate_live_session,
            ):
                yield client, claims

    def test_bootstrap_preserves_verified_canonical_and_alias_sso_origin(self):
        alias = "https://allowed-alias.test.example.com"
        for origin in (self.application.SAAS_ORIGIN, alias):
            with self.subTest(origin=origin), mock.patch.object(
                self.application, "SAAS_ORIGINS", [alias],
            ), self.identity_client(referring_origin=origin) as (client, claims):
                checked = mock.Mock(status_code=200, content=b"{}")
                checked.json.return_value = {"valid": True, "auth_epoch": 0,
                    "effective_data_scope": claims["effectiveDataScope"]}
                with mock.patch.object(self.application.httpx, "post", return_value=checked):
                    response = client.get("/api/ui/bootstrap", params={
                        "moduleKey": self.module_key, "pageKey": self.page_key,
                        "platformOrigin": "https://untrusted.test",
                    }, headers={"Referer": "https://untrusted.test/", "Origin": "https://untrusted.test"})
                self.assertEqual(response.status_code, 200, response.text)
                self.assertEqual(response.json()["platformOrigin"], origin)
                for allowed in (self.application.SAAS_ORIGIN, alias):
                    self.assertIn(allowed, response.headers["content-security-policy"])
                with closing(sqlite3.connect(self.application.DB_PATH)) as connection:
                    sessions = [json.loads(row[0]) for row in connection.execute("SELECT data FROM browser_sessions")]
                stored = next(row for row in sessions if row.get("launchNonce") == claims["launchNonce"])
                self.assertEqual(stored["platformOrigin"], origin)

    def test_sso_unknown_origin_never_reaches_exchange_or_creates_session(self):
        with self.identity_client(authenticated=False) as (client, claims), mock.patch.object(
            self.application.httpx, "post",
        ) as exchange:
            response = client.get("/api/integration/sso", params={
                "code": "zjsc_" + uuid4().hex + uuid4().hex,
                "redirect": self.sso_exchange_payload["redirect"], "launch_nonce": claims["launchNonce"],
                "platformOrigin": self.application.SAAS_ORIGIN,
            }, headers={"Referer": "https://untrusted.test/", "Sec-Fetch-Dest": "iframe"}, follow_redirects=False)
            self.assertEqual(response.status_code, 403, response.text)
            exchange.assert_not_called()
            self.assertFalse(client.cookies.get("zjsid"))
            self.assertEqual(client.get("/api/ui/bootstrap", params={
                "moduleKey": self.module_key, "pageKey": self.page_key,
            }).status_code, 401)

    def test_failed_sso_claims_do_not_persist_an_allowlisted_origin(self):
        with self.identity_client(authenticated=False) as (client, claims):
            invalid = {**self.sso_exchange_payload, "launch_nonce": claims["launchNonce"],
                "claims": {**claims, "aud": "other-application"}}
            remote = mock.Mock(status_code=200, content=b"{}", headers={"content-type": "application/json"})
            remote.json.return_value = invalid
            with mock.patch.object(self.application.httpx, "post", return_value=remote):
                response = client.get("/api/integration/sso", params={
                    "code": "zjsc_" + uuid4().hex + uuid4().hex,
                    "redirect": invalid["redirect"], "launch_nonce": claims["launchNonce"],
                }, headers={"Referer": self.application.SAAS_ORIGIN + "/terminal",
                    "Sec-Fetch-Dest": "iframe"}, follow_redirects=False)
            self.assertEqual(response.status_code, 403, response.text)
            self.assertFalse(client.cookies.get("zjsid"))
            with closing(sqlite3.connect(self.application.DB_PATH)) as connection:
                sessions = [json.loads(row[0]) for row in connection.execute("SELECT data FROM browser_sessions")]
            self.assertFalse(any(row.get("launchNonce") == claims["launchNonce"] for row in sessions))

    def test_legacy_or_invalid_origin_requires_relaunch_without_canonical_fallback(self):
        missing = object()
        invalid_origins = (missing, "", None, 123, [self.application.SAAS_ORIGIN],
            "http://saas.test.example.com", "https://untrusted.test",
            self.application.SAAS_ORIGIN + "/path", "https://user:pass@saas.test.example.com")
        for index, origin in enumerate(invalid_origins):
            with self.subTest(case=index), self.identity_client() as (client, claims):
                with closing(sqlite3.connect(self.application.DB_PATH)) as connection:
                    rows = connection.execute("SELECT session_hash,data FROM browser_sessions").fetchall()
                    session_hash, stored = next((row[0], json.loads(row[1])) for row in rows
                        if json.loads(row[1]).get("launchNonce") == claims["launchNonce"])
                    original = json.loads(json.dumps(stored))
                    if origin is missing:
                        stored.pop("platformOrigin")
                    else:
                        stored["platformOrigin"] = origin
                    connection.execute("UPDATE browser_sessions SET data=? WHERE session_hash=?",
                        (json.dumps(stored), session_hash));connection.commit()
                checked = mock.Mock(status_code=200, content=b"{}")
                checked.json.return_value = {"valid": True, "auth_epoch": 0,
                    "effective_data_scope": claims["effectiveDataScope"]}
                with mock.patch.object(self.application.httpx, "post", return_value=checked):
                    response = client.get("/api/ui/bootstrap", params={
                        "moduleKey": self.module_key, "pageKey": self.page_key,
                        "platformOrigin": self.application.SAAS_ORIGIN,
                    }, headers={"Referer": self.application.SAAS_ORIGIN + "/terminal"})
                self.assertEqual(response.status_code, 409, response.text)
                with closing(sqlite3.connect(self.application.DB_PATH)) as connection:
                    retained = json.loads(connection.execute("SELECT data FROM browser_sessions WHERE session_hash=?",
                        (session_hash,)).fetchone()[0])
                for key in ("sub", "roleIds", "pageAccess", "authEpoch", "moduleKey", "launchNonce"):
                    self.assertEqual(retained[key], original[key], key)
                if origin is missing:
                    alias = "https://allowed-alias.test.example.com"
                    nonce = uuid4().hex
                    renewed_claims = {**claims, "launchNonce": nonce, "jti": uuid4().hex,
                        "iat": datetime.now(timezone.utc).isoformat(),
                        "exp": (datetime.now(timezone.utc) + timedelta(seconds=90)).isoformat()}
                    payload = {**self.sso_exchange_payload, "claims": renewed_claims, "launch_nonce": nonce}
                    exchanged = mock.Mock(status_code=200, content=b"{}", headers={"content-type": "application/json"})
                    exchanged.json.return_value = payload
                    with mock.patch.object(self.application, "SAAS_ORIGINS", [alias]), mock.patch.object(
                        self.application.httpx, "post", side_effect=[exchanged, checked],
                    ):
                        opened = client.get("/api/integration/sso", params={
                            "code": "zjsc_" + uuid4().hex + uuid4().hex,
                            "redirect": payload["redirect"], "launch_nonce": nonce,
                        }, headers={"Referer": alias + "/terminal", "Sec-Fetch-Dest": "iframe"}, follow_redirects=False)
                        self.assertEqual(opened.status_code, 302, opened.text)
                        recovered = client.get("/api/ui/bootstrap", params={
                            "moduleKey": self.module_key, "pageKey": self.page_key})
                    self.assertEqual(recovered.status_code, 200, recovered.text)
                    self.assertEqual(recovered.json()["platformOrigin"], alias)
                    self.assertEqual(recovered.json()["actor"]["userId"], claims["sub"])

    def test_verified_session_origin_reaches_real_iframe_without_referrer(self):
        """Pair the real generated backend/bootstrap and browser, using only fake SaaS transport."""
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("Playwright is required for paired template browser verification")
        executable = next((str(path) for path in (
            Path("C:/Program Files/Google/Chrome/Application/chrome.exe"),
            Path("C:/Program Files (x86)/Google/Chrome/Application/chrome.exe"),
            Path("/usr/bin/google-chrome"), Path("/usr/bin/chromium"),
        ) if path.is_file()), None) or shutil.which("google-chrome") or shutil.which("chromium")
        if not executable:
            self.skipTest("Real Chrome/Chromium is required")
        alias = "https://allowed-alias.test.example.com"
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True, executable_path=executable)
            try:
                for origin_index, origin in enumerate((self.application.SAAS_ORIGIN, alias)):
                    for width, height in ((1440, 1000), (390, 844)):
                        with self.subTest(origin=origin, width=width), mock.patch.object(
                            self.application, "SAAS_ORIGINS", [self.application.SAAS_ORIGIN, alias],
                        ), self.identity_client(referring_origin=origin) as (client, claims):
                            checked = mock.Mock(status_code=200, content=b"{}")
                            checked.json.return_value = {"valid": True, "auth_epoch": 0,
                                "effective_data_scope": claims["effectiveDataScope"]}
                            page_route = self.sso_exchange_payload["redirect"]
                            parent_html = '''<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{margin:0}iframe{width:100vw;height:100vh;border:0}#mask{position:fixed;inset:0;background:white}</style>
<iframe id="business" inert referrerpolicy="no-referrer" src="https://testserver__ROUTE__"></iframe><div id="mask">Loading</div>
<script>const expected=__IDENTITY__;window.addEventListener('message',event=>{
if(event.source!==business.contentWindow||event.origin!=='https://testserver')return;
if(event.data.type==='zhuojian:ready'&&event.data.application_slug===expected.app&&event.data.launch_nonce===expected.nonce){business.inert=false;mask.hidden=true}
});</script>'''.replace("__ROUTE__", page_route).replace("__IDENTITY__", json.dumps({
                                "app": self.application.APP_SLUG, "nonce": claims["launchNonce"],
                            }))
                            context = browser.new_context(viewport={"width": width, "height": height},
                                has_touch=width == 390, is_mobile=width == 390)
                            page = context.new_page()
                            def route_request(route):
                                request = route.request
                                if request.url == origin + "/fixture":
                                    route.fulfill(status=200, content_type="text/html", body=parent_html)
                                elif request.url.startswith("https://testserver/"):
                                    headers = {key: value for key, value in request.headers.items() if key != "cookie"}
                                    response = client.request(request.method, request.url,
                                        headers=headers, content=request.post_data_buffer, follow_redirects=False)
                                    route.fulfill(status=response.status_code, body=response.content, headers={
                                        key: value for key, value in response.headers.items()
                                        if key not in {"content-length", "set-cookie"}})
                                else:
                                    route.fulfill(status=404, body="Fixture route not registered")
                            page.route("**/*", route_request)
                            try:
                                with mock.patch.object(self.application.httpx, "post", return_value=checked):
                                    page.goto(origin + "/fixture")
                                    page.wait_for_function("mask.hidden && !business.inert", timeout=5000)
                                    frame = page.frame_locator("#business")
                                    frame.locator("#status").filter(has_text="共 ").wait_for(timeout=5000)
                                    self.assertEqual(frame.locator("body").evaluate("() => document.referrer"), "")
                                    self.assertTrue(frame.locator("#refresh").is_enabled())
                                    self.assertLessEqual(frame.locator("body").evaluate(
                                        "() => document.documentElement.scrollWidth-document.documentElement.clientWidth"), 1)
                                    if output := os.environ.get("NATIVE_ORIGIN_SCREENSHOTS"):
                                        target = Path(output);target.mkdir(parents=True, exist_ok=True)
                                        page.screenshot(path=str(target / f"origin-{origin_index}-{width}.png"))
                            finally:
                                context.close()
            finally:
                browser.close()

    def identity_business_requests(self, *, include_directory=False):
        context = {"moduleKey": self.module_key, "pageKey": self.page_key}
        requests = [
            ("GET", "/api/ui/bootstrap", {"params": context}),
            ("POST", "/api/ui/actions/" + self.actions["query"]["actionKey"], {
                "json": self.action_body("query", uuid4().hex, {}),
            }),
            ("POST", "/api/ui/actions/" + self.actions["create"]["actionKey"], {
                "json": self.action_body("create", uuid4().hex, {"data": {"name": "test"}}),
            }),
            ("POST", "/api/ui/confirmations", {"json": {
                **self.action_body("delete", uuid4().hex, {"id": "test-record"}, 1),
                "actionKey": self.actions["delete"]["actionKey"], "confirmed": True,
            }}),
            ("GET", "/api/ui/files", {"params": {
                **context, "actionKey": self.actions["query"]["actionKey"],
            }}),
            ("POST", "/api/ui/files", {
                "params": {**context, "actionKey": self.actions["create"]["actionKey"],
                           "filename": "identity-test.txt"},
                "content": b"must not be stored",
            }),
        ]
        if include_directory:
            requests.append(("POST", "/api/ui/employees/search", {"json": {
                **context, "actionKey": self.actions["create"]["actionKey"], "query": "test",
            }}))
        return requests

    def identity_database_state(self):
        with closing(sqlite3.connect(os.environ["DATABASE_PATH"])) as connection:
            return {
                table: connection.execute(f"SELECT * FROM {table} ORDER BY rowid").fetchall()
                for table in (
                    "records", "request_results", "outbox", "page_confirmations", "stored_files",
                )
            }

    @staticmethod
    def forged_identity_headers():
        return {
            "Authorization": "Basic dGVzdDp0ZXN0",
            "X-User-Id": "forged-owner", "X-Forwarded-User": "forged-owner",
            "X-Display-Name": "forged name",
        }

    def test_identity_http_missing_sso_rejects_basic_and_forged_headers(self):
        before = self.identity_database_state()
        forged = self.forged_identity_headers()
        header_cases = (
            {}, {"Authorization": forged["Authorization"]},
            {key: value for key, value in forged.items() if key != "Authorization"}, forged,
        )
        with self.identity_client(authenticated=False) as (client, _):
            with mock.patch.object(self.application.httpx, "post") as remote:
                for headers in header_cases:
                    for method, path, kwargs in self.identity_business_requests(include_directory=True):
                        with self.subTest(method=method, path=path, headers=tuple(headers)):
                            response = client.request(method, path, headers=headers, **kwargs)
                            self.assertEqual(response.status_code, 401, response.text)
                remote.assert_not_called()
        self.assertEqual(self.identity_database_state(), before)

    def test_identity_http_expired_session_cannot_fall_back_to_headers(self):
        before = self.identity_database_state()
        with self.identity_client() as (client, _):
            cookie = client.cookies.get("zjsid")
            middleware = self.application.ServerSideSessionMiddleware
            session_id = middleware._verified_id(cookie)
            with sqlite3.connect(os.environ["DATABASE_PATH"]) as connection:
                changed = connection.execute(
                    "UPDATE browser_sessions SET expires_at=? WHERE session_hash=?",
                    (int(time.time()) - 1, middleware._digest(session_id)),
                )
                self.assertEqual(changed.rowcount, 1)
            with mock.patch.object(self.application.httpx, "post") as remote:
                for method, path, kwargs in self.identity_business_requests(include_directory=True):
                    with self.subTest(method=method, path=path):
                        response = client.request(method, path, headers={
                            **self.forged_identity_headers(), "Cookie": "zjsid=" + cookie,
                        }, **kwargs)
                        self.assertEqual(response.status_code, 401, response.text)
                remote.assert_not_called()
        self.assertEqual(self.identity_database_state(), before)

    def test_identity_http_revoked_session_deletes_server_state_without_racing_new_cookie(self):
        before = self.identity_database_state()
        for status in (401, 403):
            for method, path, kwargs in self.identity_business_requests():
                with self.subTest(status=status, method=method, path=path):
                    with self.identity_client() as (client, claims):
                        cookie = client.cookies.get("zjsid")
                        remote_response = mock.Mock(status_code=status, content=b"{}")
                        with mock.patch.object(
                            self.application.httpx, "post", return_value=remote_response,
                        ) as remote:
                            response = client.request(
                                method, path, headers=self.forged_identity_headers(), **kwargs,
                            )
                            self.assertEqual(response.status_code, status, response.text)
                            self.assertNotIn("set-cookie", response.headers)
                            remote.assert_called_once()
                            self.assertEqual(remote.call_args.args, (self.application.SSO_SESSION_CHECK_URL,))
                            self.assertEqual(remote.call_args.kwargs["json"]["user_id"], claims["sub"])
                            retried = client.request(method, path, headers={
                                **self.forged_identity_headers(), "Cookie": "zjsid=" + cookie,
                            }, **kwargs)
                            self.assertEqual(retried.status_code, 401, retried.text)
                            remote.assert_called_once()
        self.assertEqual(self.identity_database_state(), before)

    def test_identity_http_authorization_failure_is_closed_and_retryable(self):
        before = self.identity_database_state()
        for failure in ("timeout", "server-error", "invalid-epoch", "invalid-json"):
            for method, path, kwargs in self.identity_business_requests():
                with self.subTest(failure=failure, method=method, path=path):
                    with self.identity_client() as (client, claims):
                        remote_response = mock.Mock(status_code=200, content=b"{}")
                        remote_response.json.return_value = {
                            "valid": True, "auth_epoch": 1,
                            "effective_data_scope": claims["effectiveDataScope"],
                        }
                        options = {"return_value": remote_response}
                        if failure == "timeout":
                            options = {"side_effect": self.application.httpx.TimeoutException("test timeout")}
                        elif failure == "server-error":
                            remote_response.status_code = 500
                        elif failure == "invalid-json":
                            remote_response.json.side_effect = ValueError("test invalid JSON")
                        with mock.patch.object(self.application.httpx, "post", **options) as remote:
                            response = client.request(
                                method, path, headers=self.forged_identity_headers(), **kwargs,
                            )
                            self.assertEqual(response.status_code, 503, response.text)
                            remote.assert_called_once()
                        recovered = mock.Mock(status_code=200, content=b"{}")
                        recovered.json.return_value = {
                            "valid": True, "auth_epoch": 0,
                            "effective_data_scope": claims["effectiveDataScope"],
                        }
                        with mock.patch.object(self.application.httpx, "post", return_value=recovered):
                            response = client.get("/api/ui/bootstrap", params={
                                "moduleKey": self.module_key, "pageKey": self.page_key,
                            })
                            self.assertEqual(response.status_code, 200, response.text)
                            self.assertEqual(response.json()["actor"]["userId"], claims["sub"])
        self.assertEqual(self.identity_database_state(), before)

    def test_identity_http_nameless_employee_writes_reads_and_keeps_trusted_owner(self):
        for display_name in (None, "", "same name"):
            with self.subTest(display_name=display_name), self.identity_client(
                display_name=display_name,
            ) as (client, claims):
                remote = mock.Mock(status_code=200, content=b"{}")
                remote.json.return_value = {
                    "valid": True, "auth_epoch": 0, "display_name": display_name,
                    "effective_data_scope": claims["effectiveDataScope"],
                }
                record_id = uuid4().hex
                forged_data = {
                    "name": "", "created_by": "forged-owner", "userId": "forged-owner",
                    "displayName": "forged name", "note": "first",
                }
                with mock.patch.object(self.application.httpx, "post", return_value=remote) as transport:
                    bootstrap = client.get("/api/ui/bootstrap", params={
                        "moduleKey": self.module_key, "pageKey": self.page_key,
                    }, headers=self.forged_identity_headers())
                    self.assertEqual(bootstrap.status_code, 200, bootstrap.text)
                    self.assertEqual(bootstrap.json()["actor"], {
                        "userId": claims["sub"], "displayName": display_name or None,
                    })
                    for operation, params, version in (
                        ("create", {"id": record_id, "data": forged_data}, None),
                        ("update", {"id": record_id, "changes": {**forged_data, "note": "updated"}}, 1),
                    ):
                        response = client.post("/api/ui/actions/" + self.actions[operation]["actionKey"],
                            headers=self.forged_identity_headers(),
                            json=self.action_body(operation, uuid4().hex, params, version))
                        self.assertEqual(response.status_code, 200, response.text)
                    response = client.post("/api/ui/actions/" + self.actions["query"]["actionKey"],
                        json=self.action_body("query", uuid4().hex, {}))
                    self.assertEqual(response.status_code, 200, response.text)
                    self.assertEqual([(item["id"], item["note"]) for item in response.json()["items"]],
                                     [(record_id, "updated")])
                    for call in transport.call_args_list:
                        self.assertEqual(call.args, (self.application.SSO_SESSION_CHECK_URL,))
                        self.assertEqual(call.kwargs["json"]["user_id"], claims["sub"])
                        self.assertFalse(call.kwargs["trust_env"])
                with closing(sqlite3.connect(os.environ["DATABASE_PATH"])) as connection:
                    owner, version = connection.execute(
                        "SELECT created_by,version FROM records WHERE id=?", (record_id,),
                    ).fetchone()
                self.assertEqual((owner, version), (claims["sub"], 2))
                # A same-name employee cannot take ownership through JSON or headers.
                with self.identity_client(display_name=display_name) as (other_client, other_claims):
                    remote.json.return_value["effective_data_scope"] = other_claims["effectiveDataScope"]
                    with mock.patch.object(self.application.httpx, "post", return_value=remote):
                        response = other_client.post(
                            "/api/ui/actions/" + self.actions["query"]["actionKey"],
                            json=self.action_body("query", uuid4().hex, {}))
                        self.assertEqual(response.status_code, 200, response.text)
                        self.assertEqual(response.json()["items"], [])
                        before = self.identity_database_state()
                        response = other_client.post(
                            "/api/ui/actions/" + self.actions["update"]["actionKey"],
                            headers={"X-User-Id": claims["sub"]},
                            json=self.action_body("update", uuid4().hex, {
                                "id": record_id, "changes": {"created_by": other_claims["sub"]},
                            }, 2))
                        self.assertEqual(response.status_code, 403, response.text)
                        self.assertEqual(self.identity_database_state(), before)

    def test_identity_http_action_rejects_bad_credentials_despite_valid_browser_session(self):
        before = self.identity_database_state()
        body = self.action_body("create", uuid4().hex, {"data": {"name": "test"}})
        token = self.action_token("create", body["requestId"], body["params"])
        claims = self.jwt.decode(token, self.action_secret, algorithms=["HS256"],
                                 audience=self.application.APP_SLUG)
        expired = {**claims, "iat": int(time.time()) - 120, "exp": int(time.time()) - 60}
        credentials = [
            self.forged_identity_headers(),
            {"Authorization": "Bearer " + self.jwt.encode(expired, self.action_secret, algorithm="HS256")},
            {"Authorization": "Bearer " + self.jwt.encode(claims, "wrong-test-key-" * 4, algorithm="HS256")},
        ]
        with mock.patch.object(self.application.httpx, "post") as remote:
            for headers in credentials:
                with self.subTest(credential=headers["Authorization"].split()[0]):
                    response = self.client.post(
                        "/api/integration/actions/" + self.actions["create"]["actionKey"],
                        headers=headers, json=body,
                    )
                    self.assertEqual(response.status_code, 401, response.text)
            remote.assert_not_called()
        self.assertEqual(self.identity_database_state(), before)

    def test_identity_http_signed_action_owns_records_without_browser_or_display_name(self):
        owner = str(uuid4())
        record_id = uuid4().hex

        def invoke(client, operation, params, *, actor=owner, version=None):
            body = self.action_body(operation, uuid4().hex, params, version)
            original = self.action_token(operation, body["requestId"], params)
            claims = self.jwt.decode(original, self.action_secret, algorithms=["HS256"],
                                     audience=self.application.APP_SLUG)
            claims.update({
                "sub": actor,
                "effectiveDataScope": {
                    "unrestricted": False, "include_self": True,
                    "own_only": True, "department_ids": [],
                },
            })
            self.assertNotIn("displayName", claims)
            return client.post("/api/integration/actions/" + self.actions[operation]["actionKey"],
                headers={**self.forged_identity_headers(), "Authorization": "Bearer " +
                         self.jwt.encode(claims, self.action_secret, algorithm="HS256")},
                json=body)

        with self.identity_client(authenticated=False) as (client, _):
            response = invoke(client, "create", {"id": record_id, "data": {
                "name": "", "created_by": "forged-owner", "userId": "forged-owner",
                "displayName": "forged name",
            }})
            self.assertEqual(response.status_code, 200, response.text)
            response = invoke(client, "query", {})
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual([item["id"] for item in response.json()["items"]], [record_id])
            with closing(sqlite3.connect(os.environ["DATABASE_PATH"])) as connection:
                row = connection.execute("SELECT created_by FROM records WHERE id=?", (record_id,)).fetchone()
            self.assertEqual(row[0], owner)
            before = self.identity_database_state()
            response = invoke(client, "update", {"id": record_id, "changes": {"name": "attempt"}},
                              actor=str(uuid4()), version=1)
            self.assertEqual(response.status_code, 403, response.text)
            self.assertEqual(self.identity_database_state(), before)

    def test_sibling_origin_cannot_use_the_ui_session_with_simple_content_type(self):
        body = self.action_body("delete", uuid4().hex, {"id": "victim"}, expected_version=1)
        response = self.client.post(
            "/api/ui/confirmations",
            headers={
                "Origin": "https://evil-sibling.example.com",
                "Content-Type": "text/plain",
            },
            content=json.dumps({
                **body,
                "actionKey": self.actions["delete"]["actionKey"],
                "confirmed": True,
            }),
        )

        self.assertEqual(response.status_code, 403, response.text)

    def test_event_delivery_is_schema_bound_subscribed_and_conflict_safe(self):
        body = self.event_body()
        module_events = self.application.MODULES[self.module_key].setdefault(
            "events", {"publishes": [], "subscribes": []}
        )
        previous_subscriptions = list(module_events.get("subscribes") or [])
        module_events["subscribes"] = [body["event"]["eventType"]]
        token = self.event_token(body)
        try:
            accepted = self.post_event(body, token=token)
            replay = self.post_event(body, token=token)
            changed = {
                **body,
                "event": {**body["event"], "payload": {"available": 999}},
            }
            conflict = self.post_event(changed, token=token)
        finally:
            module_events["subscribes"] = previous_subscriptions

        self.assertEqual(accepted.status_code, 200, accepted.text)
        self.assertEqual(accepted.json()["status"], "accepted")
        self.assertEqual(replay.status_code, 200, replay.text)
        self.assertEqual(replay.json()["status"], "duplicate")
        self.assertEqual(conflict.status_code, 409, conflict.text)

    def test_event_delivery_rejects_invalid_scope_schema_and_unsubscribed_type(self):
        body = self.event_body()
        module_events = self.application.MODULES[self.module_key].setdefault(
            "events", {"publishes": [], "subscribes": []}
        )
        previous_subscriptions = list(module_events.get("subscribes") or [])
        try:
            module_events["subscribes"] = []
            unsubscribed = self.post_event(body)

            module_events["subscribes"] = [body["event"]["eventType"]]
            invalid_source = self.post_event({**body, "sourceApplicationSlug": "Bad Source"})
            missing_entity = {
                **body,
                "event": {
                    key: value for key, value in body["event"].items() if key != "entityId"
                },
            }
            missing = self.post_event(missing_entity, token=self.event_token(body))
            cross_enterprise = {
                **body,
                "event": {**body["event"], "enterpriseKey": "other-company"},
            }
            cross = self.post_event(cross_enterprise, token=self.event_token(body))
            wrong_claim = self.post_event(
                body,
                token=self.event_token(body, eventType="different.event.v1"),
            )
        finally:
            module_events["subscribes"] = previous_subscriptions

        self.assertEqual(unsubscribed.status_code, 403, unsubscribed.text)
        self.assertEqual(invalid_source.status_code, 422, invalid_source.text)
        self.assertEqual(missing.status_code, 422, missing.text)
        self.assertEqual(cross.status_code, 403, cross.text)
        self.assertEqual(wrong_claim.status_code, 403, wrong_claim.text)

    def test_event_fanout_scopes_consumption_to_source_and_target_module(self):
        body = self.event_body()
        second_key = "event_audit.second"
        subscriptions = {"events": {"subscribes": [body["event"]["eventType"]]}}
        with mock.patch.dict(self.application.MODULES, {
            self.module_key: subscriptions, second_key: subscriptions,
        }):
            first = self.post_event(body)
            second_body = {**body, "deliveryId": "second-" + uuid4().hex}
            second = self.post_event(second_body, token=self.event_token(second_body, targetModuleKey=second_key))
            other_source_body = {**body, "deliveryId": "other-" + uuid4().hex,
                                 "sourceApplicationSlug": "other-inventory"}
            other_source = self.post_event(other_source_body)
            for response in (first, second, other_source):
                self.assertEqual(response.status_code, 200, response.text)
                self.assertEqual(response.json()["status"], "accepted")
            with self.application.db() as connection:
                self.assertEqual(connection.execute(
                    "SELECT COUNT(*) FROM event_deliveries WHERE event_id=?", (body["event"]["eventId"],)
                ).fetchone()[0], 3)

    def test_event_route_replacement_reuses_completed_result_and_binds_new_delivery(self):
        body = self.event_body()
        with mock.patch.dict(self.application.MODULES, {
            self.module_key: {"events": {"subscribes": [body["event"]["eventType"]]}},
        }):
            self.assertEqual(self.post_event(body).status_code, 200)
            completed = {"deliveryId": body["deliveryId"], "processed": True,
                         "receipt": {"id": "receipt-one", "status": "completed", "entityId": "record-one"}}
            with self.application.db() as connection:
                connection.execute("UPDATE event_deliveries SET result=? WHERE delivery_id=?",
                                   (json.dumps(completed), body["deliveryId"]))
            replacement = {**body, "deliveryId": "replacement-" + uuid4().hex}
            replay = self.post_event(replacement)
            self.assertEqual(replay.status_code, 200, replay.text)
            self.assertEqual(replay.json()["status"], "duplicate")
            self.assertTrue(replay.json()["processed"])
            self.assertEqual(replay.json()["deliveryId"], replacement["deliveryId"])
            self.assertEqual(replay.json()["receipt"], completed["receipt"])
            rebound = {**replacement, "event": {**body["event"], "eventId": "other-" + uuid4().hex}}
            self.assertEqual(self.post_event(rebound).status_code, 409)
            changed = {**replacement, "deliveryId": "changed-" + uuid4().hex,
                       "event": {**body["event"], "payload": {"available": 99}}}
            self.assertEqual(self.post_event(changed).status_code, 409)
            with self.application.db() as connection:
                self.assertEqual(connection.execute(
                    "SELECT COUNT(*) FROM event_deliveries WHERE event_id=?", (body["event"]["eventId"],)
                ).fetchone()[0], 1)

    def test_concurrent_event_deliveries_have_one_logical_consumption(self):
        body = self.event_body()
        replacement = {**body, "deliveryId": "concurrent-" + uuid4().hex}
        with mock.patch.dict(self.application.MODULES, {
            self.module_key: {"events": {"subscribes": [body["event"]["eventType"]]}},
        }):
            with ThreadPoolExecutor(max_workers=2) as executor:
                responses = list(executor.map(self.post_event, (body, replacement)))
            self.assertEqual([r.status_code for r in responses], [200, 200])
            self.assertEqual(sorted(r.json()["status"] for r in responses), ["accepted", "duplicate"])
            with self.application.db() as connection:
                self.assertEqual(connection.execute(
                    "SELECT COUNT(*) FROM event_deliveries WHERE event_id=?", (body["event"]["eventId"],)
                ).fetchone()[0], 1)

    def test_event_inbox_upgrade_preserves_legacy_rows_and_allows_module_fanout(self):
        with closing(sqlite3.connect(":memory:")) as connection:
            connection.row_factory = sqlite3.Row
            connection.execute("""CREATE TABLE event_deliveries (
                delivery_id TEXT PRIMARY KEY,event_id TEXT NOT NULL UNIQUE,event_type TEXT NOT NULL,
                source_application_slug TEXT NOT NULL DEFAULT '',target_module_key TEXT NOT NULL DEFAULT '',
                request_hash TEXT NOT NULL DEFAULT '',result TEXT NOT NULL,received_at TEXT NOT NULL)""")
            connection.execute("INSERT INTO event_deliveries VALUES(?,?,?,?,?,?,?,?)",
                               ("d1", "e1", "event.v1", "source", "m1", "legacy-hash", '{"processed":true}', "now"))
            self.application.migrate_event_inbox(connection)
            self.application.migrate_event_inbox(connection)
            legacy = connection.execute("SELECT * FROM event_deliveries WHERE delivery_id='d1'").fetchone()
            self.assertEqual(legacy["request_hash"], "legacy-hash")
            self.assertEqual(legacy["result"], '{"processed":true}')
            connection.execute("INSERT INTO event_deliveries VALUES(?,?,?,?,?,?,?,?,?)",
                               ("d2", "e1", "event.v1", "source", "m2", "transport-hash", "content", "{}", "now"))
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute("INSERT INTO event_deliveries VALUES(?,?,?,?,?,?,?,?,?)",
                                   ("d3", "e1", "event.v1", "source", "m1", "hash", "content", "{}", "now"))

    def test_event_inbox_upgrade_does_not_discard_custom_columns(self):
        with closing(sqlite3.connect(":memory:")) as connection:
            connection.row_factory = sqlite3.Row
            connection.execute("""CREATE TABLE event_deliveries (
                delivery_id TEXT PRIMARY KEY,event_id TEXT NOT NULL UNIQUE,custom_result TEXT)""")
            connection.execute("INSERT INTO event_deliveries VALUES('d1','e1','keep-me')")
            with self.assertRaisesRegex(RuntimeError, "reviewed migration"):
                self.application.migrate_event_inbox(connection)
            self.assertEqual(connection.execute("SELECT custom_result FROM event_deliveries").fetchone()[0], "keep-me")

    def test_old_receipt_hash_is_backfilled_without_reprocessing_or_rebinding_content(self):
        body = self.event_body()
        legacy_hash = self.application.canonical_hash({**body, "targetModuleKey": self.module_key})
        completed = {"processed": True, "receipt": {"id": "old-receipt", "status": "completed"}}
        with self.application.db() as connection:
            connection.execute("""INSERT INTO event_deliveries(
                delivery_id,event_id,event_type,source_application_slug,target_module_key,
                request_hash,content_hash,result,received_at) VALUES(?,?,?,?,?,?,?,?,'before-upgrade')""",
                (body["deliveryId"], body["event"]["eventId"], body["event"]["eventType"],
                 body["sourceApplicationSlug"], self.module_key, legacy_hash, "", json.dumps(completed)))
        with mock.patch.dict(self.application.MODULES, {
            self.module_key: {"events": {"subscribes": [body["event"]["eventType"]]}},
        }):
            replacement = {**body, "deliveryId": "new-route-" + uuid4().hex}
            replay = self.post_event(replacement)
            self.assertEqual(replay.status_code, 200, replay.text)
            self.assertEqual(replay.json()["receipt"], completed["receipt"])
            self.assertEqual(replay.json()["deliveryId"], replacement["deliveryId"])
            with self.application.db() as connection:
                row = connection.execute("SELECT * FROM event_deliveries WHERE delivery_id=?", (body["deliveryId"],)).fetchone()
                self.assertEqual(row["request_hash"], legacy_hash)
                self.assertTrue(row["content_hash"])
                self.assertEqual(json.loads(row["result"]), completed)
            changed = {**body, "deliveryId": "changed-" + uuid4().hex,
                       "event": {**body["event"], "payload": {"different": True}}}
            self.assertEqual(self.post_event(changed).status_code, 409)

    def test_jwt_requires_exp_and_enforces_contract_lifetime(self):
        now = int(time.time())
        for token_type, maximum_lifetime, signing_secret in (
            ("zhuojian-action", 60, self.action_secret),
            ("zhuojian-event", 60, self.event_secret),
        ):
            base_claims = {
                "iss": "zhuojian-saas",
                "typ": token_type,
                "aud": self.application.APP_SLUG,
                "organizationId": self.organization_id,
                "iat": now,
            }
            missing_exp = self.jwt.encode(
                base_claims,
                signing_secret,
                algorithm="HS256",
            )
            with self.assertRaises(Exception) as missing_context:
                self.application.decode_jwt(missing_exp, token_type)
            self.assertEqual(missing_context.exception.status_code, 401)

            excessive = self.jwt.encode(
                {**base_claims, "exp": now + maximum_lifetime + 1},
                signing_secret,
                algorithm="HS256",
            )
            with self.assertRaises(Exception) as excessive_context:
                self.application.decode_jwt(excessive, token_type)
            self.assertEqual(excessive_context.exception.status_code, 401)

            valid = self.jwt.encode(
                {**base_claims, "exp": now + maximum_lifetime},
                signing_secret,
                algorithm="HS256",
            )
            self.assertEqual(
                self.application.decode_jwt(valid, token_type)["typ"],
                token_type,
            )

    def test_concurrent_same_request_executes_business_change_once(self):
        request_id = uuid4().hex
        record_id = uuid4().hex
        params = {"id": record_id, "data": {"name": "concurrent"}}
        body = self.action_body("create", request_id, params)
        token = self.action_token("create", request_id, params)

        def submit():
            return self.post_integration("create", body, token=token)

        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = list(pool.map(lambda _index: submit(), range(2)))

        self.assertEqual([response.status_code for response in responses], [200, 200])
        self.assertEqual(responses[0].json(), responses[1].json())
        with closing(sqlite3.connect(os.environ["DATABASE_PATH"])) as connection:
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM records WHERE id=?", (record_id,)).fetchone()[0],
                1,
            )
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM outbox WHERE entity_id=?", (record_id,)).fetchone()[0],
                1,
            )
            request_row = connection.execute(
                "SELECT state,request_hash FROM request_results WHERE request_id=?",
                (request_id,),
            ).fetchone()
            self.assertEqual(request_row[0], "completed")
            self.assertRegex(request_row[1], r"^[0-9a-f]{64}$")

    def test_business_change_and_idempotency_result_rollback_together(self):
        request_id = uuid4().hex
        record_id = uuid4().hex
        action = self.actions["create"]
        params = {"id": record_id, "data": {"name": "crash-test"}}
        actor_claims = {
            "sub": "integration-action-test-user",
            "departmentId": self.department_id,
            "roleIds": self.role_ids,
            "effectiveDataScope": self.effective_data_scope,
        }
        request_hash = self.application.action_request_hash(
            action["actionKey"],
            self.module_key,
            self.page_key,
            "integration-action-test-user",
            params,
            None,
        )

        def crash_after_business_change(connection):
            self.application.execute_business_action(
                action, params, None, actor_claims, connection
            )
            raise RuntimeError("simulated crash before request result commit")

        with self.assertRaisesRegex(RuntimeError, "simulated crash"):
            self.application.execute_idempotent_action(
                action_key=action["actionKey"],
                action=action,
                request_id=request_id,
                request_hash=request_hash,
                actor="integration-action-test-user",
                params=params,
                confirmation=None,
                require_page_confirmation=False,
                perform=crash_after_business_change,
            )

        with closing(sqlite3.connect(os.environ["DATABASE_PATH"])) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM records WHERE id=?", (record_id,)).fetchone()[0], 0)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM request_results WHERE request_id=?", (request_id,)).fetchone()[0], 0)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM outbox WHERE entity_id=?", (record_id,)).fetchone()[0], 0)

        result = self.application.execute_idempotent_action(
            action_key=action["actionKey"],
            action=action,
            request_id=request_id,
            request_hash=request_hash,
            actor="integration-action-test-user",
            params=params,
            confirmation=None,
            require_page_confirmation=False,
            perform=lambda connection: self.application.execute_business_action(
                action, params, None, actor_claims, connection
            ),
        )
        self.assertEqual(result["id"], record_id)

    def test_high_risk_integration_confirmation_expires_and_is_idempotent(self):
        record_id = uuid4().hex
        create_id = uuid4().hex
        created = self.post_integration(
            "create",
            self.action_body("create", create_id, {"id": record_id, "data": {}}),
        )
        self.assertEqual(created.status_code, 200, created.text)

        params = {"id": record_id}
        expired_id = uuid4().hex
        expired_body = self.action_body("delete", expired_id, params, expected_version=1)
        expired_token = self.action_token(
            "delete",
            expired_id,
            params,
            confirmed_at=datetime.now(timezone.utc) - timedelta(minutes=10),
        )
        expired = self.post_integration("delete", expired_body, token=expired_token)
        self.assertEqual(expired.status_code, 403, expired.text)

        request_id = uuid4().hex
        body = self.action_body("delete", request_id, params, expected_version=1)
        token = self.action_token("delete", request_id, params)
        deleted = self.post_integration("delete", body, token=token)
        repeated = self.post_integration("delete", body, token=token)
        self.assertEqual(deleted.status_code, 200, deleted.text)
        self.assertEqual(repeated.status_code, 200, repeated.text)
        self.assertEqual(deleted.json(), repeated.json())
        with closing(sqlite3.connect(os.environ["DATABASE_PATH"])) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM records WHERE id=?", (record_id,)).fetchone()[0], 0)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM consumed_confirmations WHERE request_id=?", (request_id,)).fetchone()[0], 1)

    def test_create_and_update_cannot_bypass_dedicated_status_action(self):
        record_id = uuid4().hex
        forged_create = self.post_integration(
            "create",
            self.action_body(
                "create",
                uuid4().hex,
                {"id": record_id, "data": {"status": "approved"}},
            ),
        )
        self.assertEqual(forged_create.status_code, 422, forged_create.text)

        created = self.post_integration(
            "create",
            self.action_body("create", uuid4().hex, {"id": record_id, "data": {}}),
        )
        self.assertEqual(created.status_code, 200, created.text)
        self.assertEqual(created.json()["status"], "draft")

        forged_update = self.post_integration(
            "update",
            self.action_body(
                "update",
                uuid4().hex,
                {"id": record_id, "changes": {"status": "approved"}},
                expected_version=1,
            ),
        )
        self.assertEqual(forged_update.status_code, 422, forged_update.text)
        with closing(sqlite3.connect(os.environ["DATABASE_PATH"])) as connection:
            status, version = connection.execute(
                "SELECT status, version FROM records WHERE id=?",
                (record_id,),
            ).fetchone()
        self.assertEqual((status, version), ("draft", 1))

    def test_page_high_risk_action_requires_issued_matching_confirmation(self):
        record_id = uuid4().hex
        created = self.post_integration(
            "create",
            self.action_body("create", uuid4().hex, {"id": record_id, "data": {}}),
        )
        self.assertEqual(created.status_code, 200, created.text)

        request_id = uuid4().hex
        params = {"id": record_id}
        body = self.action_body("delete", request_id, params, expected_version=1)
        unconfirmed = self.client.post(
            f"/api/ui/actions/{self.actions['delete']['actionKey']}",
            json=body,
        )
        self.assertEqual(unconfirmed.status_code, 403, unconfirmed.text)

        issued = self.client.post(
            "/api/ui/confirmations",
            json={
                **body,
                "actionKey": self.actions["delete"]["actionKey"],
                "confirmed": True,
            },
        )
        self.assertEqual(issued.status_code, 201, issued.text)
        confirmed_body = {**body, "confirmation": issued.json()}
        deleted = self.client.post(
            f"/api/ui/actions/{self.actions['delete']['actionKey']}",
            json=confirmed_body,
        )
        repeated = self.client.post(
            f"/api/ui/actions/{self.actions['delete']['actionKey']}",
            json=confirmed_body,
        )
        self.assertEqual(deleted.status_code, 200, deleted.text)
        self.assertEqual(repeated.status_code, 200, repeated.text)
        self.assertEqual(deleted.json(), repeated.json())

    def test_page_confirmation_cannot_refresh_database_issued_time(self):
        record_id = uuid4().hex
        created = self.post_integration(
            "create",
            self.action_body("create", uuid4().hex, {"id": record_id, "data": {}}),
        )
        self.assertEqual(created.status_code, 200, created.text)

        request_id = uuid4().hex
        params = {"id": record_id}
        body = self.action_body("delete", request_id, params, expected_version=1)
        issued = self.client.post(
            "/api/ui/confirmations",
            json={
                **body,
                "actionKey": self.actions["delete"]["actionKey"],
                "confirmed": True,
            },
        )
        self.assertEqual(issued.status_code, 201, issued.text)
        confirmation = issued.json()
        stale_database_time = (
            datetime.now(timezone.utc)
            - timedelta(seconds=self.application.CONFIRMATION_MAX_AGE_SECONDS + 1)
        ).isoformat()
        with closing(sqlite3.connect(os.environ["DATABASE_PATH"])) as connection:
            connection.execute(
                "UPDATE page_confirmations SET confirmed_at=? WHERE confirmation_id=?",
                (stale_database_time, confirmation["confirmationId"]),
            )
            connection.commit()

        forged_fresh_time = {
            **confirmation,
            "confirmedAt": datetime.now(timezone.utc).isoformat(),
        }
        rejected = self.client.post(
            f"/api/ui/actions/{self.actions['delete']['actionKey']}",
            json={**body, "confirmation": forged_fresh_time},
        )
        self.assertIn(rejected.status_code, {403, 409}, rejected.text)
        with closing(sqlite3.connect(os.environ["DATABASE_PATH"])) as connection:
            self.assertEqual(
                connection.execute(
                    "SELECT COUNT(*) FROM records WHERE id=?",
                    (record_id,),
                ).fetchone()[0],
                1,
            )


if __name__ == "__main__":
    unittest.main()
