# Chapter 1: Getting started and adding your sites

## What this chapter covers

You are here because you look after a WordPress site and want to do it from
QuillPress. This chapter gets you from nothing to a connected site.

You will find where the commands live, and connect a site: with your
browser, by pasting an application password, on WordPress.com, and when you
look after more than one. It ends with what your role on a site means, and
how to sign out of a site for good.

At the end you will have a site connected, and QuillPress will greet you by your
role on it.

## What QuillPress is

QuillPress is an app for looking after WordPress websites. It writes pages
and posts, opens the ones already there, and publishes your changes. It also
writes accessible forms. You write in its own plain text editor, and you
look after your sites in the WordPress Workbench.

Three promises run through the whole feature:

- **Nothing reaches your site until you send it.** Saving with Ctrl+S only
  ever saves on your computer. Sending is always a separate command, and
  publishing always asks first.
- **Your site keeps its look.** QuillPress works on the words and pictures inside
  your pages. Your theme, its layout and its design stay in WordPress.
- **Nothing is deleted for good without asking.** Posts, pages and comments
  go to WordPress's own Trash. The Media Library has no Trash, so deleting a
  file asks you to confirm it by name, and says it cannot be undone.

QuillPress talks to your site through WordPress's own REST API, the same doorway
the block editor uses. You do not need to install a plugin for anything in
this manual except forms, which need the QUILL Accessible Forms plugin on
the site (Chapter 12 explains why).

## Turning it on

There is nothing to turn on. WordPress and Forms are what QuillPress is for,
and both are there as soon as you start it.

**Safe Mode** turns WordPress off, because it uses the network. If you
started QuillPress in Safe Mode, every WordPress command says "WordPress is
off in Safe Mode. Start the app normally to use it." Forms is partly
different: writing a form, checking it and filling it in yourself still work
in Safe Mode, because they never leave your computer.

## Where everything is

QuillPress splits the work in two. You write in the editor, and you look
after your sites in the **WordPress Workbench**, a window of its own with
every site you have connected.

The editor's menu bar is short:

- **File** starts and opens pages and posts, saves, publishes and schedules,
  and opens the Workbench.
- **Edit** has Undo Publish and Undo Publish Time.
- **WordPress** connects and switches sites, opens the Media Library,
  Properties and Previous Versions, checks a page before you publish it, and
  has the commands for your sites as a whole: Open Local Draft, Site-wide
  Find and Replace, Undo Site Fix and Sites.
- **Forms** has New Form, Check This Form, Fill It In Yourself and Form
  Properties.
- **View** has the Command Palette.
- **AI** has Ask About This Document and Choose Your AI.
- **Help** has the QuillPress Guide and About.

**The WordPress Workbench** opens with **File > WordPress Workbench...**.
Comments, the Media Library, categories, menus, settings, people, plugins
and themes all live there. Chapter 2 is a tour of it.

**The Command Palette** (Ctrl+Shift+P) is in the View menu. Type part of a
command's name and press Enter.

**Keys.** A command that has a key shows it beside its row in the menu.
Chapter 16 lists them all. You do not need them to get started.

## What you need before you connect

You need three things:

- **Your site's address,** for example `https://example.org`. It must start
  with https. QuillPress never sends a password to a site over plain http.
- **Your WordPress username,** or the email address you sign in with.
- **An application password.** This is a separate password WordPress makes
  for one app. It is not the password you sign in with. It is made of 24
  letters and numbers, usually shown in groups of four, and you can take it
  away again at any time from your WordPress profile without changing your
  real password.

You do not need to make the application password yourself if your site is
reasonably new. QuillPress can ask your site for one through your browser, and
the site hands it straight back.

## Connecting a self-hosted site with your browser

This is the easy way, and the one to try first.

1. Choose **WordPress > Connect a Site...**. The Connect a WordPress Site
   window opens on **Kind of site**. When no site is connected yet,
   QuillPress opens this window for you as it starts.
2. Leave Kind of site on **My own WordPress site (self-hosted)**.
3. Tab to **Site address** and type your site's address, for example
   `https://example.org`.
4. If you like, Tab to **Name for this site** and type a short name, such as
   "Community Radio". QuillPress uses it in every list and every confirmation.
   Leave it empty to use the site's own title.
5. Press **Get Password with My Browser**.

Your browser opens your site's own Authorize Application page. Sign in there
if it asks. The page names QUILL as the app asking for a password. Choose
**Approve**.

What happens next depends on how new your site is:

- **On a newer site,** the password comes straight back to QuillPress, which
  checks it, saves it and says "Connected to Community Radio as Editor", with
  your own site name and role. You can close the browser tab.
- **On an older site,** WordPress shows you the new password on its own
  page, with a Copy button. Copy it and come back to QuillPress, where a small
  window, Paste the Application Password, is waiting with one field. If the
  password is already on your clipboard, QuillPress has put it in the field for
  you. Press Connect.

Either way, the password never passes through anything but your browser,
your site and your own computer. It is kept in Windows' own Credential
Manager, never in a settings file.

**If the site has application passwords turned off,** usually by a security
plugin, QuillPress says so in one sentence: "Application passwords are turned off
on Community Radio. Ask the site's administrator to turn them on."

## Connecting by pasting an application password

Use this when the browser route does not suit you, or when your site's
administrator gave you a password.

1. In your browser, sign in to your site and open your profile. In the
   WordPress dashboard that is **Users > Profile**.
2. Find the **Application Passwords** section near the bottom. Type a name
   such as "QuillPress on my laptop" and press **Add New Application Password**.
3. WordPress shows the new password once. Copy it.
4. In QuillPress, choose **WordPress > Connect a Site...**.
5. Type the site's address, then your **Username**, then paste the password
   into **Application password**.
6. Press **Connect**.

QuillPress checks the connection before it saves anything. It asks the site who
you are and what the site is called, so a wrong password is caught here, in
words, and not the first time you try to publish. When it works you hear
"Connected to" the site's name, "as" and your role.

If it does not work, the Connect window opens again with a **Problem** field
at the top saying what went wrong, and everything you typed is still there.
The commonest sentences are:

- "Community Radio did not accept the application password. Check it belongs
  to this account, then reconnect." The password was made under a different
  user, or a character was lost when you copied it.
- "Community Radio does not know that username. Check it and reconnect."
- "QUILL only connects to WordPress sites over HTTPS, so your password is
  never sent in the clear. Check that the address starts with https://."
- "A security setting on Community Radio blocked QUILL. Ask the site's
  administrator to allow the WordPress REST API and application passwords."

Chapter 15 has the rest, with what to do about each one.

## WordPress.com sites

A WordPress.com site is meant to be connected by signing in to
WordPress.com in your browser, on every plan, the free one included, with
nothing to install. That sign-in needs its own WordPress.com app
registration, and this build does not have it yet, so the Connect window
does not offer it: its **Kind of site** list has only My own WordPress site.
When the registration arrives, a second kind, **A WordPress.com site**,
appears there.

So, for now:

- **On a WordPress.com plan that allows plugins,** your site accepts an
  application password at its own address. Choose My own WordPress site,
  type your site's address, and connect with the browser or by pasting, as
  above. Everything in this manual then works.
- **On a plan without plugins,** wait for the build that brings WordPress.com
  sign-in. When it comes, you will choose A WordPress.com site in the Kind of
  site list, press Get
  Password with My Browser, approve QuillPress on WordPress.com, and sign in once.
  QuillPress will keep you signed in from then on.

## Looking after more than one site

Connect each site the same way. There is no limit, and you can connect the
same site twice with two different accounts, for example as yourself and as
a test author.

**WordPress > Sites...** (Ctrl+Shift+T) lists every site you have connected. Each
row gives the site's name, its address and your role there. From the list
you can:

- **Rename** a site, which changes only what QuillPress calls it;
- **Verify** it, which checks the password still works and says "Community
  Radio accepts QUILL. You are Editor there.";
- **Make Default**, so New and Open start there;
- **Remove** it, which forgets the connection on this computer. Nothing on
  the site changes, and your local drafts for it stay.

The list also names the application password QuillPress is using on each site,
so you can match it to the one in your WordPress profile.

**WordPress > Switch Site...** is the quick way to change your
default site. It opens a short list, and you hear "Default site:" and the
name you chose.

**A document always stays with the site it came from.** Switching the
default never moves an open page to another site. Every confirmation names
the site as well as the page, for example "Publish 'Spring Workshop' to
Community Radio?", which matters most when two of your sites have pages with
the same title. And if you publish a page to a site that is not your
default, Check Before Publishing reminds you: "This goes to Community Radio,
not your default site, Home Blog."

## What your role on a site means

WordPress gives every account a role: Administrator, Editor, Author,
Contributor or Subscriber. QuillPress asks the site what your account may do
before it opens a window.

- **If your role cannot use a window at all,** you hear one sentence, such
  as "Your account on Community Radio is an Author, which cannot manage
  users", and nothing opens.
- **If it can use part of a window,** you only get the buttons that will
  work.
- **If you are a Contributor,** you cannot publish yourself. Publish or
  Update sends your post for review instead, and says so. An Editor or
  Administrator then publishes it.
- **If the site refuses something anyway,** you hear why in words, such as
  "Your account on Community Radio can only change items you wrote
  yourself."

## Signing out of a site

Removing a site from Sites only forgets it on this computer. The application
password still exists on the site.

To stop that password working everywhere, revoke it on the site itself. In
your browser, sign in to the site and open your profile, which in the
WordPress dashboard is **Users > Profile**. In the **Application Passwords**
section, find the password QuillPress is using, which Sites names, and
choose **Revoke**. Then remove the site in **WordPress > Sites...**. Your
local drafts stay.

Do this when you give away a computer, or when you stop looking after a site.

## Where to next

- Next: [Chapter 2: A tour of the WordPress Workbench](wordpress-forms-02-the-workbench.html)
- [Contents](wordpress-forms-guide.html)
