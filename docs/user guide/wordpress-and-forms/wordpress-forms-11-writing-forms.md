# Chapter 11: Writing a form

## What this chapter covers

You need a form: a contact form, an event sign-up, a membership renewal, a
survey or a feedback page. You want it to work for everyone who fills it in,
and you want to build it without dragging boxes round a web page.

This chapter shows why QuillPress writes forms as text, and what the QAF
form language looks like. You will start a form from a template, add
questions, write rules that show and hide questions, set the form's
properties, check it for problems, and fill it in yourself with your screen
reader.

By the end you will have a finished, checked form on your computer.
Everything in this chapter happens on your own computer, needs no site, and
works in Safe Mode. Chapter 12 covers forms on a site, and Chapter 13 covers
forms in the Workbench, Gravity Forms included.

## Why forms are text here

Making a form usually means dragging boxes around a web page, which is one
of the hardest things on the web to do with a screen reader. But a form is
really structured text: a title, some pages and sections, the questions,
their choices, and a few rules. QuillPress is good at text, so that is how you
write one.

You write the form as a short plain text document in the **QAF form
language**, the language of the QUILL Accessible Forms plugin for WordPress.
You check it, and then you fill it in yourself, with your screen reader,
before anyone else sees it.

## Where everything is

The four form commands are in QuillPress's **Forms** menu: **New Form...**,
**Check This Form...**, **Fill It In Yourself...** and **Form
Properties...**. None of them has a shortcut key. Open the menu with Alt+O.

Check This Form, Fill It In Yourself and Form Properties work on the form in
the editor.

## Form files

A form is an ordinary text file whose name ends in `.qaf`. New Form saves it
where you choose, and **File > Save Local As...** (Ctrl+S) saves your
changes. You can read it in any text editor. A form saved by an earlier
build with the `.bfl` ending works the same.

## Starting a form

1. Choose **Forms > New Form...**. The New Form window opens on **Title**.
2. Type the form's title, the name your visitors will see.
3. Tab to **Template** and choose one. There are seven, each a few questions
   you can change:
   - **Blank:** one question to start from.
   - **Contact form:** name, email address and a message.
   - **Event registration:** name, email, how many are coming, and access
     arrangements, asked only when needed.
   - **Membership renewal:** contact details, membership level, and how they
     would like the newsletter.
   - **Survey:** a rating, a yes or no, and room to say more.
   - **Accessibility feedback:** where the problem was, what happened, what
     they use, and whether to reply.
   - **Volunteer sign-up:** contact details, the days they can help, and
     what they would like to do.
4. Press **Next**. The ordinary Save As window opens, with a file name made
   from your title. Choose a folder and press Save.

You hear, for example, "Saved Ask us anything.qaf, a contact form with 3
questions." The new form opens straight away, ready to change.

## What a form looks like

Here is the Event registration template, as QuillPress writes it:

```
bfl 1
form "Spring fair"

text #name "Your name"
  @required
  @autocomplete "name"
email #email "Email address"
  @required
  @description "We send your confirmation here."
  @autocomplete "email"
number #guests "How many people are coming, including you?"
  @required
  @description "A number from 1 to 10."
  @default 1
  @min 1
  @max 10
radio #access "Do you need any access arrangements?"
  + No
  + Yes
textarea #access_details "Tell us what you need"
  @when #access is "yes"
```

Read it a line at a time:

- **The first line,** `bfl 1`, says which version of the form language this
  is. Leave it alone.
- **`form`** gives the form's title.
- **Each question** starts on a line of its own: the kind of question, its
  id (the word after the `#`), and its label in quotes. The id is the name
  rules use for the question; visitors never see it.
- **The indented lines** under a question are its settings, starting with
  `@`, and its choices, starting with `+`.
- **`@when`** is a rule: Tell us what you need only appears when somebody
  answers Yes.

The template writes the first questions for you. After that you type more
in the same shape. It is ordinary text, so copy and paste work on it, and
the quickest way to add a question is often to copy one and change it.

## The form language in more detail

### Pages and sections

A long form is easier in pages. A `page` line starts one, optionally with a
title, and everything indented under it belongs to it. A `section` groups
questions under a heading, with its own id and label:

```
page
  section #about "About you"
    text #name "Your name"
      @required
  select #country "Country"
    @library "countries"

page "Your session"
  radio #size "T-shirt size"
    + Small
    + Large
```

### The settings you will use most

- `@required`: the visitor must answer it.
- `@description "..."`: help text, read with the question. Say what is
  expected, such as "A number from 1 to 10".
- `@placeholder "..."`: an example shown inside an empty box. It is never a
  label: a placeholder disappears as soon as someone types.
- `@autocomplete "..."`: an autofill hint, so the visitor's browser can fill
  in their name, email, phone or address. The usual hints are `name`,
  `email`, `tel` and `street-address`.
- `@default ...`: the answer the question starts with.
- `@min` and `@max`: the smallest and largest number. `@minlength` and
  `@maxlength` do the same for the length of text.
- `@library "..."`: take the choices from a ready-made choice library, such
  as `countries`, instead of listing them.
- `@when ...`: show the question only when the condition is true.
- `@calculate ...`: work the answer out from other answers.

### Choices

Each choice is a `+` line. QuillPress stores a choice by a value made from its
words, in small letters with hyphens, so "Large print" is stored as
`large-print`. A rule can name either the words or the value, in any
capitals.

### Conditions and calculations

Conditions and calculations use one small expression language. A question
is named by its id with a `#`:

- comparing: `#type is "business"`, `#type is not "business"`,
  `#age > 17`, `#age is at least 18`;
- empty or not: `#phone is empty`, `#consent is filled`;
- words: `#email contains "@"`;
- a list: `#country is one of ["uk", "ie"]`;
- dates: `#date is before today()`, `#date is within 7 days of today()`;
- joining: `and`, `or` and `not`, as in `#age > 17 and #consent is filled`;
- arithmetic, for `@calculate`: `#tickets * 5`, or
  `round(#total * 1.2, 2)`.

Fill It In Yourself, later in this chapter, shows what your rules and
calculations work out, so you can check each one means what you meant.

## Adding a question

Type a question on a line of its own, where you want it in the form.

1. Start with the kind of question, such as `text`, `email`, `phone`,
   `number`, `radio`, `select` or `textarea`.
2. Then a space, a `#`, and an id: a short name with no spaces, such as
   `#phone`. Each id is used once.
3. Then a space and the label in quotation marks: the question, as visitors
   will hear it.
4. On the lines under it, indented by two spaces, type its settings, each
   starting with `@`, and its choices, each starting with `+`.

For example:

```
radio #reply "Best way to reply"
  + Email
  + Phone
```

A line starting `page` begins a new page, and everything indented under it
belongs to that page.

After adding a question, run Check This Form. It names any line it could not
read, in the form language's own words.

### The kinds of question

- **Text:** one line of text, such as a name; several lines, such as a
  message; a number; an email address; a phone number; a web address; an
  amount of money; a password; a hidden value visitors never see.
- **Choosing:** one from a drop-down list; several from a list; one from a
  group of buttons; check as many as apply; one check box to agree to
  something; one on-or-off switch.
- **Scales:** a score out of five; how likely they are to recommend you,
  from 0 to 10; how much they agree with each statement; a grid of the same
  choices for several questions; putting choices in order; a quiz question
  with a right answer.
- **Dates and times:** a date; a time; both; a first and last date.
- **People and places:** a name in parts; a postal address in parts.
- **Other:** a file they send; a signature; a number worked out from other
  answers; a group of questions they can fill in more than once; and text
  shown on the form that is not a question.

A payment question can be written in the form source too. Taking a real
payment needs a compatible QAF WordPress plugin on the site; see
[Payments](wordpress-forms-12-forms-on-the-web-and-paper.html#payments-stripe-paypal-and-square).
Fields some sites use to make posts or register users remain site-managed.

## Rules

A rule is an `@when` line under the question it shows. The question appears
only when the condition is true:

```
phone #phone "Phone number"
  @when #reply is "phone"
```

The condition names another question by its id, with a `#`, and compares its
answer. Conditions and calculations, earlier in this chapter, lists what you
can write. A calculation is an `@calculate` line, such as `@calculate
#tickets * 5`.

Check This Form tells you when a rule names a question that does not exist,
or can never show a required question.

## Form Properties

**Forms > Form Properties...** holds everything about the form that
is not a question:

- **Title:** the form's name;
- **Description:** a sentence or two shown above the questions;
- **Language:** the language the form is written in, as a short code such
  as `en`, `fr` or `pt-BR`;
- **Submit button:** what the send button says;
- **Success message:** what visitors read after sending;
- **Redirect to:** a web address to go to after sending, instead of the
  message;
- **Let visitors save and continue later:** for a long form.

At the bottom, **On the site (read only)** says what the website decides:
whether the CAPTCHA and the spam trap are on, how many email notifications
there are, and the form's number on the site once it is published. You read
these here; you change them on the site. You hear "Form properties saved in
the document." when you press OK.

## Checking a form

**Forms > Check This Form...** looks for anything that would make
the form hard to fill in, and lists what to fix, most serious first:

- a question with no label, or with only a placeholder for one;
- a group of choices with no question for the group;
- a question marked required only with an asterisk or a word, instead of
  Required;
- a format rule, such as a smallest number, with no help text saying what is
  expected;
- name, email, phone and address questions without an autofill hint, so the
  browser cannot fill them in, for example "Phone number has no autofill
  hint, so the browser cannot fill it in. The hint is tel.";
- a rule that names a question that does not exist, or that can never show
  a required question;
- an empty page, or more than 30 questions on one page;
- the same id used twice;
- a list of more than 15 choices, which would be easier as a choice library.

Anything QuillPress could not read is listed first, in the form language's own
words, such as a word it did not expect. Lines that start "On the site
today" are different: they say where the forms plugin on your website
currently reads your form differently from how it is written, so you know
before you publish.

Press Enter or **Go to It** to go to the line. After you fix something,
**Check Again** reads the form afresh. When there is nothing left you hear
"Check This Form found nothing to fix."

## Fill It In Yourself

**Forms > Fill It In Yourself...** opens your form as a real window,
built from the same text, and you fill it in as a visitor would.

- **Tab** moves from question to question. Each one is an ordinary edit
  box, check box, list or group of radio buttons, so your screen reader says
  its label, its group, and "required" where it is.
- **Rules work as you answer.** When an answer makes a question appear or
  disappear, QuillPress tells you, for example "Phone number appears." or "Phone
  number is hidden."
- **Answers that are worked out,** such as a total, update as you type.
- **Next** goes to the next page, but first checks this page: if a required
  question has no answer, QuillPress tells you which, and puts you on it. **Back**
  goes back.
- **Language,** at the top, lets you try the form in each language it is
  translated into.
- **Submit** sends nothing. It shows **What Would Be Sent**: "Nothing was
  sent. This is what the form would send:", then each question and its
  answer, anything that still needs an answer, and what the rules worked
  out.
- **Close**, or Escape, leaves without keeping anything.

If a question is hard to understand by ear here, it will be hard for your
visitors too. This is the moment to fix it.

## A walk-through: a contact form with a rule

1. **Forms > New Form...**, title "Ask us anything", template Contact form,
   Next, Save.
2. Move to the end of the form and type a new question:
   `radio #reply "Best way to reply"`. Under it, indented by two spaces,
   type `+ Email` and, on the next line, `+ Phone`.
3. Under that, type `phone #phone "Phone number"`, and on the next line,
   indented, `@when #reply is "phone"`.
4. **Forms > Check This Form...** says the phone question has no autofill
   hint. Go to It, and add a line `@autocomplete "tel"` under it. Check
   Again.
5. **Forms > Fill It In Yourself...**. Tab through. Choose Phone and hear
   "Phone number appears." Submit, and read What Would Be Sent.

## Where to next

- Previous: [Chapter 10: Shop, events, SEO, memberships and redirects](wordpress-forms-10-shop-events-seo-memberships.html)
- Next: [Chapter 12: Forms on your site](wordpress-forms-12-forms-on-the-web-and-paper.html)
- [Contents](wordpress-forms-guide.html)
