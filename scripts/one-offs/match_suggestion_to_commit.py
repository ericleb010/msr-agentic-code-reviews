###
### This was just a test Python script to validate our RQ1 approach. Committing it for reference later.
###

from unidiff import PatchSet
import subprocess

api_response = {
  "url": "https://api.github.com/repos/Korridzy/bez_durakov_parser/pulls/comments/2428881943",
  "pull_request_review_id": 3335209152,
  "id": 2428881943,
  "node_id": "PRRC_kwDOOqrzp86QxcwX",
  "diff_hunk": "@@ -339,53 +317,137 @@ def _restore_auction_rates(self, rate_params):\n \n             # Define the columns to process\n             columns = ['I', 'II', 'III', 'IV']\n-            conflict_teams = []  # List to track teams with rate conflicts\n+\n+            # Define rate distribution based on rate_params\n+            rate_distribution = []\n+            for _ in range(rate_params['dvaipo_quan']):\n+                rate_distribution.append(2.5)\n+            for _ in range(rate_params['dva_quan']):\n+                rate_distribution.append(2.0)\n+            for _ in range(rate_params['jedanipo_quan']):\n+                rate_distribution.append(1.5)",
  "path": "bd_game.py",
  "commit_id": "446b96fb1f7a7dc025bc028fac70aa09dc48f89f",
  "original_commit_id": "446b96fb1f7a7dc025bc028fac70aa09dc48f89f",
  "user": {
    "login": "Copilot",
    "id": 175728472,
    "node_id": "BOT_kgDOCnlnWA",
    "avatar_url": "https://avatars.githubusercontent.com/in/946600?v=4",
    "gravatar_id": "",
    "url": "https://api.github.com/users/Copilot",
    "html_url": "https://github.com/apps/copilot-pull-request-reviewer",
    "followers_url": "https://api.github.com/users/Copilot/followers",
    "following_url": "https://api.github.com/users/Copilot/following{/other_user}",
    "gists_url": "https://api.github.com/users/Copilot/gists{/gist_id}",
    "starred_url": "https://api.github.com/users/Copilot/starred{/owner}{/repo}",
    "subscriptions_url": "https://api.github.com/users/Copilot/subscriptions",
    "organizations_url": "https://api.github.com/users/Copilot/orgs",
    "repos_url": "https://api.github.com/users/Copilot/repos",
    "events_url": "https://api.github.com/users/Copilot/events{/privacy}",
    "received_events_url": "https://api.github.com/users/Copilot/received_events",
    "type": "Bot",
    "user_view_type": "public",
    "site_admin": False
  },
  "body": "The rate_distribution list construction can be simplified using list multiplication. Replace the three for-loops with a single list concatenation: `rate_distribution = [2.5] * rate_params['dvaipo_quan'] + [2.0] * rate_params['dva_quan'] + [1.5] * rate_params['jedanipo_quan']`\n```suggestion\n            rate_distribution = [2.5] * rate_params['dvaipo_quan'] + [2.0] * rate_params['dva_quan'] + [1.5] * rate_params['jedanipo_quan']\n```",
  "created_at": "2025-10-14T11:56:12Z",
  "updated_at": "2025-10-14T11:56:14Z",
  "html_url": "https://github.com/Korridzy/bez_durakov_parser/pull/58#discussion_r2428881943",
  "pull_request_url": "https://api.github.com/repos/Korridzy/bez_durakov_parser/pulls/58",
  "_links": {
    "self": {
      "href": "https://api.github.com/repos/Korridzy/bez_durakov_parser/pulls/comments/2428881943"
    },
    "html": {
      "href": "https://github.com/Korridzy/bez_durakov_parser/pull/58#discussion_r2428881943"
    },
    "pull_request": {
      "href": "https://api.github.com/repos/Korridzy/bez_durakov_parser/pulls/58"
    }
  },
  "reactions": {
    "url": "https://api.github.com/repos/Korridzy/bez_durakov_parser/pulls/comments/2428881943/reactions",
    "total_count": 0,
    "+1": 0,
    "-1": 0,
    "laugh": 0,
    "hooray": 0,
    "confused": 0,
    "heart": 0,
    "rocket": 0,
    "eyes": 0
  },
  "start_line": None,
  "original_start_line": 322,
  "start_side": "RIGHT",
  "line": None,
  "original_line": 328,
  "side": "RIGHT",
  "author_association": "CONTRIBUTOR",
  "original_position": 51,
  "position": 1,
  "subject_type": "line"
}

# My confidence with this mapping is like 20%
right_start_line = api_response["original_start_line"]
right_line =  api_response["original_line"]
left_start_line = api_response["start_line"]
left_line =  api_response["line"]

if api_response["side"] == "RIGHT":
    suggestion_start = right_start_line if right_start_line is not None else right_line
    suggestion_end = right_line
else:
    suggestion_start = left_start_line if left_start_line is not None else left_line
    suggestion_end = left_line

file_name = api_response["path"]
diff_header = f"diff --git a/{file_name} b/{file_name}\n--- {file_name}\n+++ {file_name}\n"

commit1_patch = f"{diff_header}@@ -319,13 +319,8 @@ def _restore_auction_rates(self, rate_params):\n             columns = ['I', 'II', 'III', 'IV']\n \n             # Define rate distribution based on rate_params\n-            rate_distribution = []\n-            for _ in range(rate_params['dvaipo_quan']):\n-                rate_distribution.append(2.5)\n-            for _ in range(rate_params['dva_quan']):\n-                rate_distribution.append(2.0)\n-            for _ in range(rate_params['jedanipo_quan']):\n-                rate_distribution.append(1.5)\n+            rate_distribution = [2.5] * rate_params['dvaipo_quan'] + [2.0] * rate_params['dva_quan'] + \\\n+                                [1.5] * rate_params['jedanipo_quan']\n \n             # Iterate over each column\n             for col in columns:\n@@ -437,8 +432,8 @@ def _restore_auction_rates(self, rate_params):\n                     rate = auction_data[team][col]['rate']\n \n                     base_points = points / rate\n-                    # Round to nearest integer to handle floating point precision issues\n-                    base_points_rounded = round(base_points)\n+                    # Use int(base_points + 0.5) for consistent rounding without banker's rounding issues\n+                    base_points_rounded = int(base_points + 0.5)\n \n                     if base_points_rounded not in valid_values:\n                         warnings.warn("
commit2_patch = f"{diff_header}@@ -426,7 +426,7 @@ def _restore_auction_rates(self, rate_params):\n                     total_points[team] += auction_data[team][col]['bid'] + auction_data[team][col]['points']\n \n                 # Validate that points divided by rate are in the valid range\n-                valid_values = {0, 100, 200, 300, 400, 500, 600, 700, 800, 900, 1000, 1100, 1200, 1300, 1400, 1500}\n+                valid_values = set(range(0, 1600, 100))\n                 for team in auction_data:\n                     points = auction_data[team][col]['points']\n                     rate = auction_data[team][col]['rate']"
commit3_patch = f"{diff_header}@@ -3,7 +3,6 @@\n import warnings\n from pprint import pprint\n from datetime import datetime\n-import math\n \n class XLSParseError(Exception):\n     def __init__(self, message):\n@@ -432,8 +431,8 @@ def _restore_auction_rates(self, rate_params):\n                     rate = auction_data[team][col]['rate']\n \n                     base_points = points / rate\n-                    # Use int(base_points + 0.5) for consistent rounding without banker's rounding issues\n-                    base_points_rounded = int(base_points + 0.5)\n+                    # Use proper rounding that works for both positive and negative numbers\n+                    base_points_rounded = int(base_points + (0.5 if base_points >= 0 else -0.5))\n \n                     if base_points_rounded not in valid_values:\n                         warnings.warn("

merged = """
diff -u bd_game.py bd_game.py
--- bd_game.py
+++ bd_game.py
@@ -3,7 +3,6 @@
 import warnings
 from pprint import pprint
 from datetime import datetime
-import math

 class XLSParseError(Exception):
     def __init__(self, message):
@@ -319,13 +318,8 @@
             columns = ['I', 'II', 'III', 'IV']

             # Define rate distribution based on rate_params
-            rate_distribution = []
-            for _ in range(rate_params['dvaipo_quan']):
-                rate_distribution.append(2.5)
-            for _ in range(rate_params['dva_quan']):
-                rate_distribution.append(2.0)
-            for _ in range(rate_params['jedanipo_quan']):
-                rate_distribution.append(1.5)
+            rate_distribution = [2.5] * rate_params['dvaipo_quan'] + [2.0] * rate_params['dva_quan'] \
+                                [1.5] * rate_params['jedanipo_quan']

             # Iterate over each column
             for col in columns:
@@ -431,14 +425,14 @@
                     total_points[team] += auction_data[team][col]['bid'] + auction_data[team][col]['points']

                 # Validate that points divided by rate are in the valid range
-                valid_values = (0, 100, 200, 300, 400, 500, 600, 700, 800, 900, 1000, 1100, 1200, 1300, 1400, 1500)
+                valid_values = set(range(0, 1600, 100))
                 for team in auction_data:
                     points = auction_data[team][col]['points']
                     rate = auction_data[team][col]['rate']

                     base_points = points / rate
-                    # Round to nearest integer to handle floating point precision issues
-                    base_points_rounded = round(base_points)
+                    # Use proper rounding that works for both positive and negative numbers
+                    base_points_rounded = int(base_points + (0.5 if base_points >= 0 else -0.5))

                     if base_points_rounded not in valid_values:
                         warnings.warn(
"""

merged = PatchSet.from_filename("/home/knox/test_diff_merged")
pass
