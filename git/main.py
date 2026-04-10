import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()


def fetch_json(url, headers):
    """Выполняет GET-запрос и возвращает JSON или ошибку."""
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()
        return resp.json(), None
    except requests.exceptions.RequestException as err:
        return None, str(err)


def is_not_empty(value):
    """Проверяет, что значение не null и не пустая строка."""
    return value is not None and value != ""


def count_filled_fields(data, fields):
    """Считает количество заполненных полей."""
    return sum(1 for field in fields if is_not_empty(data.get(field)))


def main():
    errors = []

    # GitHub Setup
    gh_base = os.getenv("GITHUB_API_URL")
    gh_token = os.getenv("GITHUB_TOKEN")
    gh_headers = {
        "Authorization": f"Bearer {gh_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    # GitHub Profile
    gh_user, err = fetch_json(f"{gh_base}/user", gh_headers)
    if err:
        errors.append("github /user: не удалось загрузить профиль")
    gh_username = gh_user.get("login") if gh_user else None
    gh_fields = ["login", "name", "bio", "email"]
    gh_profile_filled = count_filled_fields(gh_user, gh_fields) \
        if gh_user else 0

    # GitLab Setup
    gl_base = os.getenv("GITLAB_API_URL")
    gl_token = os.getenv("GITLAB_TOKEN")
    gl_headers = {"PRIVATE-TOKEN": gl_token}

    # GitLab Profile
    gl_user, err = fetch_json(f"{gl_base}/user", gl_headers)
    if err:
        errors.append("gitlab /user: не удалось загрузить профиль")
    gl_username = gl_user.get("username") if gl_user else None
    gl_fields = ["username", "state", "location", "public_email"]
    gl_profile_filled = count_filled_fields(gl_user, gl_fields) \
        if gl_user else 0

    # GitHub Repos
    repos_data, err = fetch_json(f"{gh_base}/user/repos", gh_headers)
    if err:
        errors.append(
            "github /user/repos: не удалось загрузить репозитории"
        )
        total_repos = 0
        total_stars = 0
        total_forks = 0
        most_popular_repo = None
        languages = []
    else:
        repos = repos_data if isinstance(repos_data, list) else []
        total_repos = len(repos)
        total_stars = sum(r.get("stargazers_count", 0) for r in repos)
        total_forks = sum(r.get("forks_count", 0) for r in repos)

        if repos:
            most_popular_repo = max(
                repos, key=lambda r: r.get("stargazers_count", 0)
            )["name"]
        else:
            most_popular_repo = None

        lang_set = set()
        for repo in repos:
            lang_url = repo.get("languages_url")
            if not lang_url:
                continue
            lang_data, l_err = fetch_json(lang_url, gh_headers)
            if l_err:
                r_name = repo.get("name", "unknown")
                errors.append(
                    f"github /languages: не удалось загрузить языки "
                    f"репозитория {r_name}"
                )
            elif lang_data:
                lang_set.update(lang_data.keys())
        languages = sorted(lang_set)

    result = {
        "github_username": gh_username,
        "gitlab_username": gl_username,
        "total_repos": total_repos,
        "total_stars": total_stars,
        "total_forks": total_forks,
        "most_popular_repo": most_popular_repo,
        "languages": languages,
        "github_profile_filled": gh_profile_filled,
        "gitlab_profile_filled": gl_profile_filled,
        "errors": errors,
    }

    with open("result.json", "w", encoding="utf-8") as f:
        json.dump(result, f, indent=3, ensure_ascii=False)


if __name__ == "__main__":
    main()
