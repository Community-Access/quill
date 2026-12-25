# Chapter 12: Forms on your site

## What this chapter covers

You have written and checked a form, and now people need to fill it in. On a
WordPress site that job belongs to the QUILL Accessible Forms plugin.

This chapter covers the plugin, where a form's responses arrive, bringing
forms in from other form builders, and taking payments. It ends with what is
kept private and what Safe Mode turns off.

By the end you will know what your site needs, and where people's answers
arrive.

## QUILL Accessible Forms

WordPress has no forms of its own. Something on the site has to show the
form to visitors, check and store their answers, send the emails and keep
spam out. QuillPress runs on your computer, so it cannot do that for your
visitors. That job belongs to a plugin: **QUILL Accessible Forms**, made by
the same people as QuillPress, free and MIT-licensed. It used to be called
BITS Accessible Forms.

The plugin reads the same form language QuillPress writes. It also has its
own accessible builder screens in the dashboard, and that is where a form is
made live on the site.

To use it, install QUILL Accessible Forms on your site in the usual way, or
ask your site's administrator to. The Workbench's Plugins list (Chapter 8)
names it when it is there. A site that still runs it under its old name,
BITS Accessible Forms, works too.

QuillPress has no command that sends a form file to a site. Write, check
and try the form in QuillPress (Chapter 11), then build it on the site in
the plugin's own screens. Once it is there, the Workbench looks after it.

## Reading the responses

The Workbench reads responses from every site, under **Needs My Attention >
Form Responses** and each site's **Forms > Responses**. On a form, Enter, or
**Show Its Responses**, lists what people sent to it. On a response, Enter
reads every answer in the details pane. Chapter 13 shows everything you can
do there.

To be told when a response arrives, turn on the Watch for new form responses
in Workbench Options (Chapter 8).

**Responses are people's personal details.** QuillPress reads them only
while you are looking at them, never writes them to a log, and saves them
only where you choose, such as with **Edit > Export List...** in the
Workbench.

## Bringing forms in from other builders

Forms made in other WordPress form plugins are brought in on the site, by
QUILL Accessible Forms' own Import and Export screen, which reads forms from
Gravity Forms, WPForms, Contact Form 7, Ninja Forms and Google Forms, and
lists anything it could not bring across in an import report, so nothing
goes missing without a word. The same screen can export a form back to those
builders.

If your site runs Gravity Forms, you can build and change its forms in the
Workbench, and copy a form from one plugin to the other (Chapter 13).

## Privacy and Safe Mode

- Payment details and website passwords never pass through QuillPress.
  Payment fields, CAPTCHA keys and the like stay on your website.
- Writing, checking and filling in a form send nothing anywhere.
- In Safe Mode nothing on a site can be changed. Writing a form, Check This
  Form and Fill It In Yourself still work.

## Payments: Stripe, PayPal and Square

A form can take a fee, an order total or a donation through Stripe, PayPal
or Square. Taking payments needs a QUILL Accessible Forms plugin that
supports them. An older plugin can still host ordinary forms.

The site handles checkout and keeps the provider's keys. They are set up in
your site's WordPress administration, with the provider's test keys first.
QuillPress never asks for these secrets. Never use real card details for
testing. Refunds take place in the provider's own dashboard.

Fill It In Yourself does not take a payment.

The site owner's side, with keys, webhooks, test mode and live mode, is in
the plugin's guide, *Taking payments: a guide for site owners*.

## Where to next

- Previous: [Chapter 11: Writing a form](wordpress-forms-11-writing-forms.html)
- Next: [Chapter 13: Forms in the Workbench, and Gravity Forms](wordpress-forms-13-forms-in-the-workbench.html)
- [Contents](wordpress-forms-guide.html)
