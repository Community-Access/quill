from __future__ import annotations

from dataclasses import dataclass, replace

from quill.core.error_codes import CodedError

WORDPRESS_PROVIDER_ID = "wordpress"
WRITEFREELY_PROVIDER_ID = "writefreely"
MICROPUB_PROVIDER_ID = "micropub"
GHOST_PROVIDER_ID = "ghost"

PUBLISHING_OPERATION_VERIFY = "verify"
PUBLISHING_OPERATION_BROWSE = "browse"
PUBLISHING_OPERATION_LOAD = "load"
PUBLISHING_OPERATION_UPDATE = "update"
PUBLISHING_OPERATION_CREATE = "create"
PUBLISHING_OPERATION_PUBLISH = "publish"
PUBLISHING_OPERATION_SCHEDULE = "schedule"
PUBLISHING_OPERATIONS = (
    PUBLISHING_OPERATION_VERIFY,
    PUBLISHING_OPERATION_BROWSE,
    PUBLISHING_OPERATION_LOAD,
    PUBLISHING_OPERATION_UPDATE,
    PUBLISHING_OPERATION_CREATE,
    PUBLISHING_OPERATION_PUBLISH,
    PUBLISHING_OPERATION_SCHEDULE,
)


class PublishingOperationCancelled(CodedError):
    """Raised when a caller-supplied cancellation check stops an in-flight operation."""

    code = "QUILL-PUBLISH-OPERATION-CANCELLED"


AUTH_METHOD_APP_PASSWORD = "app_password"
AUTH_METHOD_PASSWORD = "password"
AUTH_METHOD_BROWSER_SESSION = "browser_session"
AUTH_METHOD_EMAIL_LINK = "email_link"
AUTH_METHOD_ACCESS_TOKEN = "access_token"
AUTH_METHOD_API_KEY = "api_key"


@dataclass(frozen=True, slots=True)
class PublishingAuthMethodDefinition:
    id: str
    name: str
    description: str
    requires_identifier: bool = False
    requires_secret: bool = False


@dataclass(frozen=True, slots=True)
class PublishingProviderDefinition:
    id: str
    name: str
    help_text: str
    default_content_format: str
    supported_auth_methods: tuple[str, ...]
    implemented_auth_methods: tuple[str, ...]
    supported_content_kinds: tuple[str, ...]
    implemented_content_kinds: tuple[str, ...]
    supported_operations: tuple[str, ...]
    implemented_operations: tuple[str, ...]
    content_kind_labels: dict[str, str]
    content_kind_plural_labels: dict[str, str]


AUTH_METHOD_DEFINITIONS: dict[str, PublishingAuthMethodDefinition] = {
    AUTH_METHOD_APP_PASSWORD: PublishingAuthMethodDefinition(
        id=AUTH_METHOD_APP_PASSWORD,
        name="Application password",
        description="Use a username or email plus an application password.",
        requires_identifier=True,
        requires_secret=True,
    ),
    AUTH_METHOD_PASSWORD: PublishingAuthMethodDefinition(
        id=AUTH_METHOD_PASSWORD,
        name="Site password",
        description="Use a normal account password when a provider supports it.",
        requires_identifier=True,
        requires_secret=True,
    ),
    AUTH_METHOD_BROWSER_SESSION: PublishingAuthMethodDefinition(
        id=AUTH_METHOD_BROWSER_SESSION,
        name="Browser sign-in",
        description="Sign in through a browser-based flow managed by the provider.",
    ),
    AUTH_METHOD_EMAIL_LINK: PublishingAuthMethodDefinition(
        id=AUTH_METHOD_EMAIL_LINK,
        name="Email sign-in link",
        description="Use a provider flow that sends a one-time sign-in link by email.",
        requires_identifier=True,
    ),
    AUTH_METHOD_ACCESS_TOKEN: PublishingAuthMethodDefinition(
        id=AUTH_METHOD_ACCESS_TOKEN,
        name="App token",
        description="Use a token the site gives you for one app, instead of a password.",
        requires_secret=True,
    ),
    AUTH_METHOD_API_KEY: PublishingAuthMethodDefinition(
        id=AUTH_METHOD_API_KEY,
        name="Admin API key",
        description="Use a key the site gives one integration, instead of a password.",
        requires_secret=True,
    ),
}


PROVIDER_DEFINITIONS: dict[str, PublishingProviderDefinition] = {
    WORDPRESS_PROVIDER_ID: PublishingProviderDefinition(
        id=WORDPRESS_PROVIDER_ID,
        name="WordPress",
        help_text=(
            "Works with WordPress.com, self-hosted WordPress, and compatible hosts "
            "that expose the standard WordPress REST API."
        ),
        default_content_format="html",
        supported_auth_methods=(AUTH_METHOD_APP_PASSWORD,),
        implemented_auth_methods=(AUTH_METHOD_APP_PASSWORD,),
        supported_content_kinds=("post", "page"),
        implemented_content_kinds=("post", "page"),
        supported_operations=PUBLISHING_OPERATIONS,
        implemented_operations=PUBLISHING_OPERATIONS,
        content_kind_labels={"post": "Post", "page": "Page"},
        content_kind_plural_labels={"post": "Posts", "page": "Pages"},
    ),
    # WriteFreely and Write.as (quill/core/writefreely): new Markdown posts to a
    # blog or to Drafts. The password signs in once; the token is the secret.
    WRITEFREELY_PROVIDER_ID: PublishingProviderDefinition(
        id=WRITEFREELY_PROVIDER_ID,
        name="WriteFreely",
        help_text=(
            "Works with Write.as and any WriteFreely instance. Posts go to one of "
            "your blogs, or to Drafts, as Markdown."
        ),
        default_content_format="markdown",
        supported_auth_methods=(AUTH_METHOD_PASSWORD,),
        implemented_auth_methods=(AUTH_METHOD_PASSWORD,),
        supported_content_kinds=("post",),
        implemented_content_kinds=("post",),
        supported_operations=(
            PUBLISHING_OPERATION_VERIFY,
            PUBLISHING_OPERATION_CREATE,
            PUBLISHING_OPERATION_PUBLISH,
        ),
        implemented_operations=(
            PUBLISHING_OPERATION_VERIFY,
            PUBLISHING_OPERATION_CREATE,
            PUBLISHING_OPERATION_PUBLISH,
        ),
        content_kind_labels={"post": "Post"},
        content_kind_plural_labels={"post": "Posts"},
    ),
    # Micropub (quill/core/micropub): Micro.blog and IndieWeb sites. A pasted app
    # token or an IndieAuth browser sign-in; the token is the secret either way.
    MICROPUB_PROVIDER_ID: PublishingProviderDefinition(
        id=MICROPUB_PROVIDER_ID,
        name="Micropub",
        help_text=(
            "Works with Micro.blog and any site with a Micropub endpoint. Posts go "
            "to your site, or to one of your Micro.blog blogs, published or as drafts."
        ),
        default_content_format="html",
        supported_auth_methods=(AUTH_METHOD_ACCESS_TOKEN, AUTH_METHOD_BROWSER_SESSION),
        implemented_auth_methods=(AUTH_METHOD_ACCESS_TOKEN, AUTH_METHOD_BROWSER_SESSION),
        supported_content_kinds=("post",),
        implemented_content_kinds=("post",),
        supported_operations=(
            PUBLISHING_OPERATION_VERIFY,
            PUBLISHING_OPERATION_CREATE,
            PUBLISHING_OPERATION_PUBLISH,
        ),
        implemented_operations=(
            PUBLISHING_OPERATION_VERIFY,
            PUBLISHING_OPERATION_CREATE,
            PUBLISHING_OPERATION_PUBLISH,
        ),
        content_kind_labels={"post": "Post"},
        content_kind_plural_labels={"post": "Posts"},
    ),
    # Ghost (quill/core/ghost): a site's Admin API key, which signs a short-lived
    # token for each request; the key is the secret.
    GHOST_PROVIDER_ID: PublishingProviderDefinition(
        id=GHOST_PROVIDER_ID,
        name="Ghost",
        help_text=(
            "Works with any Ghost site, on Ghost(Pro) or your own server. Posts are "
            "published or kept as drafts, using an Admin API key from a custom "
            "integration."
        ),
        default_content_format="html",
        supported_auth_methods=(AUTH_METHOD_API_KEY,),
        implemented_auth_methods=(AUTH_METHOD_API_KEY,),
        supported_content_kinds=("post",),
        implemented_content_kinds=("post",),
        supported_operations=(
            PUBLISHING_OPERATION_VERIFY,
            PUBLISHING_OPERATION_CREATE,
            PUBLISHING_OPERATION_PUBLISH,
        ),
        implemented_operations=(
            PUBLISHING_OPERATION_VERIFY,
            PUBLISHING_OPERATION_CREATE,
            PUBLISHING_OPERATION_PUBLISH,
        ),
        content_kind_labels={"post": "Post"},
        content_kind_plural_labels={"post": "Posts"},
    ),
}


def available_publishing_providers() -> tuple[PublishingProviderDefinition, ...]:
    return tuple(PROVIDER_DEFINITIONS.values())


def register_publishing_provider(definition: PublishingProviderDefinition) -> None:
    normalized = definition.id.strip().lower()
    if not normalized:
        raise ValueError("Publishing provider id is required.")
    PROVIDER_DEFINITIONS[normalized] = (
        definition if definition.id == normalized else replace(definition, id=normalized)
    )


def unregister_publishing_provider(provider_id: str) -> None:
    normalized = provider_id.strip().lower()
    if normalized == WORDPRESS_PROVIDER_ID:
        raise ValueError("The built-in WordPress publishing provider cannot be unregistered.")
    PROVIDER_DEFINITIONS.pop(normalized, None)


def publishing_provider_definition(provider_id: str) -> PublishingProviderDefinition | None:
    normalized = provider_id.strip().lower()
    return PROVIDER_DEFINITIONS.get(normalized)


def publishing_provider_display_name(provider_id: str) -> str:
    definition = publishing_provider_definition(provider_id)
    if definition is not None:
        return definition.name
    return provider_id.strip() or "Unknown provider"


def publishing_provider_help_text(provider_id: str) -> str:
    definition = publishing_provider_definition(provider_id)
    return definition.help_text if definition is not None else ""


def default_content_format_for_provider(provider_id: str) -> str:
    definition = publishing_provider_definition(provider_id)
    return definition.default_content_format if definition is not None else "html"


def auth_method_definition(auth_method_id: str) -> PublishingAuthMethodDefinition:
    normalized = auth_method_id.strip().lower()
    return AUTH_METHOD_DEFINITIONS.get(
        normalized, AUTH_METHOD_DEFINITIONS[AUTH_METHOD_APP_PASSWORD]
    )


def publishing_auth_method_name(auth_method_id: str) -> str:
    return auth_method_definition(auth_method_id).name


def provider_auth_methods(provider_id: str) -> tuple[str, ...]:
    return provider_implemented_auth_methods(provider_id)


def provider_supported_auth_methods(provider_id: str) -> tuple[str, ...]:
    definition = publishing_provider_definition(provider_id)
    return definition.supported_auth_methods if definition is not None else ()


def provider_implemented_auth_methods(provider_id: str) -> tuple[str, ...]:
    definition = publishing_provider_definition(provider_id)
    return definition.implemented_auth_methods if definition is not None else ()


def provider_content_kinds(provider_id: str) -> tuple[str, ...]:
    definition = publishing_provider_definition(provider_id)
    return definition.implemented_content_kinds if definition is not None else ()


def provider_supported_operations(provider_id: str) -> tuple[str, ...]:
    definition = publishing_provider_definition(provider_id)
    return definition.supported_operations if definition is not None else ()


def provider_implemented_operations(provider_id: str) -> tuple[str, ...]:
    definition = publishing_provider_definition(provider_id)
    return definition.implemented_operations if definition is not None else ()


def provider_supports_operation(provider_id: str, operation: str) -> bool:
    normalized = operation.strip().lower()
    return normalized in provider_implemented_operations(provider_id)


def provider_supported_content_kinds(provider_id: str) -> tuple[str, ...]:
    definition = publishing_provider_definition(provider_id)
    return definition.supported_content_kinds if definition is not None else ()


def provider_content_kind_label(
    provider_id: str,
    content_kind: str,
    *,
    plural: bool = False,
) -> str:
    definition = publishing_provider_definition(provider_id)
    normalized = content_kind.strip().lower()
    if definition is None:
        label = normalized.replace("_", " ").title()
        return label + "s" if plural else label
    if plural:
        singular = definition.content_kind_labels.get(normalized, normalized.title())
        return definition.content_kind_plural_labels.get(normalized, singular + "s")
    return definition.content_kind_labels.get(normalized, normalized.replace("_", " ").title())
