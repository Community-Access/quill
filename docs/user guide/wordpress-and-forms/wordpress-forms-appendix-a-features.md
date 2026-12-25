# Appendix A: Every WordPress feature QuillPress uses

## What this appendix covers

You are a site administrator deciding what a security plugin may safely
hide, or you are curious what QuillPress asks your site for. This appendix
is for you.

QuillPress talks to your site through WordPress's own REST API, which a site
offers as a set of routes: one for posts, one for the Media Library, and so
on. This appendix lists every group of routes QuillPress uses, what it uses
it for, where you reach that in QuillPress, and what happens on a site that
does not offer it. "The Workbench" below means the WordPress Workbench's
place for that job.

## How to read it

- **Where** is the command's place in QuillPress's menus, or the place in
  the Workbench. Chapter 16 has the keys.
- **When the site lacks it.** QuillPress reads each site's list of routes
  once a session, before it offers anything. A command whose route is
  missing stays in the menu, because your other sites may have it, but when
  you choose it on that site it says why in one sentence and sends nothing.

## Writing and the site's content

| Feature and routes | Where | When the site lacks it |
|---|---|---|
| Pages and posts: `posts`, `pages` | File: New Post, New Page, Open Page or Post, Save Draft to Site, Publish or Update. WordPress: Properties, Move to Trash. The Workbench's Posts and Pages | "Community Radio does not offer its pages and posts to QUILL." A security plugin is hiding them. |
| The site's own kinds: `types` | File > Open Page or Post (Events and the like beside Posts and Pages); the Workbench's More Content Types | Open offers only Posts and Pages, and says nothing. |
| Versions and autosaves: `revisions`, `autosaves` | WordPress > Previous Versions; the unsaved-version question in Open; autosave every two minutes | Previous Versions lists only what QuillPress kept on your computer. |
| Scheduling (part of `posts` and `pages`) | File > Schedule Publish; the Workbench's Calendar | As for pages and posts. |
| Categories and tags: `categories`, `tags` | Properties; New Post; the Workbench's Categories and Tags | The pickers are empty; the window says the role or site cannot. |
| Custom fields (the registered fields of `posts` and `pages`) | Properties, in the Workbench | "Community Radio has no custom fields for a post." |
| Comments: `comments` | The Workbench's Comments | The Workbench says the site does not offer its comments. |
| Find and replace across the site (part of `posts` and `pages`) | WordPress > Site-wide Find and Replace | As for pages and posts. |
| Many changes at once: `batch/v1` | Site-wide Find and Replace, Undo Site Fix; Merge Into and several rows at once in the Workbench | "Community Radio does not offer this. It may be turned off, or the site may need a newer WordPress." Nothing is changed. Batches arrived in WordPress 5.6. |

## Blocks and patterns

| Feature and routes | Where | When the site lacks it |
|---|---|---|
| Synced patterns: `blocks`, `wp_pattern_category` | The Workbench's Appearance > Patterns, and By Name > Patterns Used | The list is empty. |

## Pictures and media

| Feature and routes | Where | When the site lacks it |
|---|---|---|
| The Media Library: `media` | WordPress > Media Library; the Workbench's Media | "Community Radio does not offer its Media Library to QUILL." |
| Editing a picture: `media/{id}/edit` | The Workbench's Media: Edit Picture | "Community Radio offers no edits QUILL can make to" the picture. |
| Replacing a file: a plugin's replace route where the site lists one; otherwise `media`, `posts`, `pages` and `blocks`, and `redirection/v1` for the redirect | The Workbench's Media: Replace File | Without a replace route, the new file is uploaded and every use pointed at it. Where Enable Media Replace is active, its wp-admin screen is offered too. |
| Remaking sizes: `media/{id}/post-process` | The Workbench's Media: Regenerate Sizes | "Community Radio cannot remake a picture's sizes. That needs WordPress 6.9 or later." |

## The site's look

| Feature and routes | Where | When the site lacks it |
|---|---|---|
| Colours and sizes: `global-styles/{id}` | The Workbench's Appearance > Global Styles | Says the theme sets no colours or font sizes, or is not a block theme. |
| Themes: `themes` | The Workbench's Appearance > Themes | The role sentence, if your role cannot see them. |
| Fonts: `font-collections`, `font-families`, `font-faces` | The Workbench's Appearance > Fonts | "Community Radio has no font library. It needs WordPress 6.5 or newer and a block theme." |
| Templates: `templates`, `template-parts` | The Workbench's Appearance > Templates and Template Parts | "Community Radio uses a classic theme, so it has no block templates." |

## Menus and widgets

| Feature and routes | Where | When the site lacks it |
|---|---|---|
| Menus: `menus`, `menu-items`, `menu-locations`, `navigation` | The Workbench's Menus and Navigation, with Add Menu Item and Add New Pages Automatically; the "Add it to a menu?" question | "Community Radio does not offer its menus to QUILL." |
| What a menu can hold: `types`, `taxonomies`, `search` | The Workbench's Add Menu Item | Only the kinds the site lists are offered, with Custom Links always there. |
| Menu history: `navigation` revisions | Earlier Versions, on a menu in the Workbench | "Community Radio keeps no history of its Navigation blocks." Classic menus use the versions QuillPress keeps on your computer. |
| Widgets: `sidebars`, `widgets` | The Workbench's Appearance > Widgets and Sidebars | Says the site has no widget areas. |

## Running the site

| Feature and routes | Where | When the site lacks it |
|---|---|---|
| Settings: `settings` | The Workbench's Settings | "Only an administrator on Community Radio can change site settings." |
| Health: `wp-site-health/v1/tests` | The Workbench's Site Health | Each test the site could not run is one line, such as "the site could not run this test"; for a role that cannot run them, "Health checks: only an administrator can run them." |
| Space used: `wp-site-health/v1/directory-sizes` | The Workbench's Site Health > Information | "Community Radio does not say how much space it uses. That needs WordPress 5.6 or later." |
| People: `users`, `users/me` | The Workbench's People > Users, and Site > Your Profile; your role on every window | The role sentence; your own profile is still yours. |
| Application passwords: `users/{id}/application-passwords`, `introspect` | WordPress > Sites; the Workbench's People > Application Passwords | "Community Radio did not say which application password QUILL is using." |
| Plugins: `plugins` | The Workbench's Plugins | "Your account on Community Radio is an Editor, which cannot manage plugins.", or, where a security plugin hides the route, "Community Radio does not offer this." |
| Abilities: `wp-abilities/v1` | The Workbench's Abilities | "Community Radio offers no abilities for AI. That needs WordPress 6.9 or later, and a site or plugin that describes some." |

## Plugins QuillPress recognises

These are not part of WordPress itself. Each is offered only when the
plugin's own routes are on the site.

| Feature and routes | Where | When the site lacks it |
|---|---|---|
| QUILL Accessible Forms: `qaf/v1` (or the older `baf/v1`) | The Workbench's Forms, Responses and the site's Spam page | The Workbench shows no QUILL Accessible Forms forms. With only `baf/v1`, the spam settings are read only. |
| The Events Calendar: `tribe/events/v1` | The Workbench's Events Calendar | The Workbench has no Events Calendar. |
| WooCommerce: `wc/v3` | The Workbench's Shop and its places | The Workbench's Shop says the site has no shop. |
| Gravity Forms: `gf/v2` | The Workbench's Forms, Responses, Feeds and Results; New Gravity Form, Edit Form; Test This Form; Copy to Site | The Workbench shows no Gravity Forms forms. |
| Paid Memberships Pro: its Abilities, or the older `pmpro/v1` | The Workbench's Memberships and a person's membership commands | The Workbench adds no membership rows. |
| Redirection: `redirection/v1` | The Workbench's Redirects and 404 Log | Redirects names the plugins that keep redirects in their own screens. |
| Yoast SEO: its registered fields, and its bulk editor routes | Properties; the Workbench's SEO and Bulk SEO Editor | Anything neither way reaches is named in the preview and left for wp-admin. |

Provider credentials and checkout for form payments are managed by
WordPress, not by QuillPress.

## Files on your own computer

WXR export and import (the Workbench's Tools > WXR Files) have no route of
their own. Export reads `posts`, `pages`, `blocks`, each content type,
`users`, `categories`, `tags`, every taxonomy, `media`, `comments`, `menus`
and `menu-items`, and writes the file on your computer. Import reads the
file on your computer and makes drafts through the same routes, matching
people through `users`. What the account may not read is left out and
named.

## Across all your sites

Needs My Attention and Across Sites, in the Workbench, read the routes above
from every connected site. A site that does not answer is named, and the
rest carry on.

## Where to next

- Previous: [Chapter 17: WordPress Workbench reference](wordpress-forms-17-workbench-reference.html)
- [Contents](wordpress-forms-guide.html)
