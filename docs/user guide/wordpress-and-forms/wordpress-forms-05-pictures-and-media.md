# Chapter 5: Pictures and the Media Library

## What this chapter covers

Pictures, sound and video make a page, and they are where most
accessibility problems hide. This chapter covers all of it.

You will put a picture from your Media Library in a page with good
alternative text, work with the Media Library in the Workbench, replace a
file that pages already use, edit a picture on the site, hear what a sighted
visitor sees, and tidy the library. It ends with posting from the other
QuillVille apps.

By the end every picture on your page will say what it shows, and you will
know where every file in your library is used.

## Putting a picture in a page

A picture goes into a page from your site's Media Library.

1. With your page open, choose **WordPress > Media Library...**. The
   WordPress Workbench opens on your site's Media.
2. Move to the file you want.
3. Press the Applications key and choose **Insert into the Document**. The
   picture goes in at your caret. A file from a different site than your
   page's is refused, and you are told why.

The picture window opens, and that is where you say everything about it:

- **Alternative text:** what the picture tells someone who cannot see it.
- **Decorative:** check this for a divider, a border or a texture, so screen
  readers skip it. While it is checked, Suggest Alternative Text is off.
- **Caption:** visible text under the picture, for names or a photo credit.
- **Display width:** how wide it shows. The proportions are always kept.
  Choose one from the list or type a whole number of pixels. Anything else
  is refused when you press Insert, and the window stays open with
  everything you typed.
- **File size:** which of the sizes WordPress made of the picture to use,
  such as "Medium, 300 wide", when the picture is already in the library.
- **Use as featured image:** the picture that stands for the whole page in
  lists and when the page is shared.
- **Link to:** where the picture links to, if anywhere.

Press **Insert**. You hear "Picture inserted:" and its alternative text.

Sound and video from the library go in as players, and documents, such as a
PDF, go in as a link.

## Writing good alternative text

Alternative text is read instead of the picture. A few habits make it good:

- Say what the picture is for, in a sentence or two. "Volunteers sorting
  donations at the spring fair" says more than "people at tables".
- If the picture shows words, such as a poster or a sign, read them out.
- Leave out "image of" or "picture of". A screen reader already says it is a
  picture, and Check Before Publishing flags it.
- Never use the file name. `IMG_2041.jpg` tells nobody anything, and QuillPress
  flags that too.
- If the picture adds nothing a visitor needs, such as a decorative
  flourish, check Decorative and write nothing.
- For a chart or a diagram, keep the alternative text short and put the
  detail in a paragraph after the picture.

## Asking AI for help with pictures

Two buttons in the picture window use the AI you chose in **AI > Choose Your
AI...** (Ctrl+4). QuillPress tells you what it sends before it sends anything.

- **Suggest Alternative Text** sends the picture and the text around it, and
  puts the suggestion in the Alternative text field for you to read and
  change. Nothing is saved until you choose OK or Insert. If the AI thinks
  the picture is decorative, QuillPress says so instead of inventing words. For a
  chart it may also write a fuller description, and QuillPress offers to add it
  as a paragraph after the picture.
- **Describe Image** gives you a longer description, just for you, in a
  window you can read and copy.

If AI is switched off, or you are in Safe Mode, QuillPress says so and sends
nothing.

## The Media Library

**WordPress > Media Library...** opens the Workbench at your site's
**Media**. Chapter 2 explains how the Workbench
moves. Each row is one file, with its title, its type, its alternative text
and when it was uploaded, newest first. Type in the filter box and press
Enter to search the library.

Under Media are smaller lists: **Pictures**, **Audio**, **Video**,
**Documents**, **Unattached** (files no page claims), **Without Alt Text**,
and **Housekeeping**, described at the end of this chapter.

On a file:

- **Enter**, or **View or Play**, opens the file in your browser. That is
  how you listen to a sound file or watch a video.
- **Properties** (`Alt+Enter`) changes its title, alternative text, caption
  and description on the site. Select several files to change them all at
  once.
- **Edit > Copy Link** (`Ctrl+Shift+C`) puts its address on the clipboard.

The rest are on the context menu (the Applications key, or Shift+F10):

- **Insert into the Document** puts it at the caret of your page, as the
  first section of this chapter shows.
- **Replace File...** puts a new file in its place. The next section shows
  how.
- **Edit Picture...** turns, flips or crops a picture, to a shape or by
  numbers in percent, after a preview that says the result in words.
  WordPress keeps the original and makes the edit a new picture. Its last
  choice, **Scale, crop or turn the original on this computer**, changes the
  original itself: type 1200 wide, 800 high, 50%, turn 90, or crop and four
  percentages. QuillPress downloads it, changes it here, says the size and weight
  before and after, then sends it back with Replace File, and has WordPress
  make its smaller copies again.
- **Regenerate Sizes** remakes a picture's smaller copies, so the theme shows
  it right everywhere.
- **Attach to a Post or Page...** finds a post or page by words or number and
  makes it the file's parent, which some galleries and themes use. **Detach**
  takes it off again. Ctrl+Z undoes either.
- **Download...** saves the file on this computer, where you choose.
- **Copy to Site...** copies it to another of your sites.
- **Counts by Status** says how many files of each kind the library holds.
- **Open in wp-admin** opens the file's own screen in your browser, for the
  few things only wp-admin does, such as scaling the original.
- **Delete Permanently...** deletes the file from the site.

**Deleting a file cannot be undone.** WordPress has no Trash for media. QuillPress
names the file and asks you to confirm, and says it cannot be undone. If a
page still uses it, the picture goes missing from that page. Use
**Download...** first if you want a copy, and By Name > Media Usage (Chapter
9) to see where a file is used.

**Remove from Library...** in the Media Library window saves a copy first, in
your Documents folder under "Removed from WordPress", and removes nothing if
the site sends a web page, an error or nothing at all instead of the file. If
the copy is a different size from the one the site reports, which happens
when a site shrinks its files after they are uploaded, QUILL asks: "The copy
on this computer is a different size from the site's. Remove it from the
library anyway?" No is the default, and Escape answers No.

## Replacing a file

You have a new menu PDF, or a better photo, and pages already use the old
one. Replace File puts the new file in the old one's place, so you do not
have to find every page yourself.

1. In the Workbench, go to **Media** and arrow to the file you are
   replacing.
2. Press the Applications key and choose **Replace File...**.
3. Choose the new file on your computer. It can be up to 64 MB, of any type
   the Media Library takes.

QuillPress then asks the site what it can do. What happens next depends on the
answer.

### When the site can replace a file in place

Some media plugins let a file be swapped over the REST API. When your site
has one, the file keeps its address, and every page that uses it simply
shows the new one.

The preview says what is there now and what is coming, such as the old and
new file's name, size and type, and that the address stays the same. It also
says that QuillPress cannot put the old file back. Press **Replace File**.

QuillPress then reads the file back from the site. You hear "Replaced. The address
is the same", with the address. For a picture, its sizes are remade too. If
the site gave the file a new address after all, QuillPress says so, and warns that
links to the old address may break.

### When it cannot

WordPress itself has no way to swap a file in place. On most sites QuillPress
offers a choice, under **How**:

- **Upload it as a new file and point every use at it (the address
  changes).** This works on every site.
- **Open Enable Media Replace in wp-admin (the address stays the same).**
  This is offered only when the Enable Media Replace plugin is active on the
  site.

**Opening Enable Media Replace.** QuillPress opens the file's edit screen in your
browser, where the plugin's Replace Media box is. You need to be signed in to
wp-admin there. Replace the file in the browser, then come back and press F5.

**Uploading and pointing every use at it.**

1. QuillPress finds every post, page, synced pattern, featured image and custom
   field that uses the old file.
2. QuillPress asks about **The Old File** first, so the preview can tell you
   whether you can change your mind afterwards:
   - **Keep the old file in the library**, the safe choice;
   - **Delete the old file permanently once every use is moved (cannot be
     undone)**. It is deleted only if every use really was moved. QuillPress
     reads the site again after moving them: if something still uses the
     file, a list could not be read, or a custom field may hold the file's
     number, the old file is kept and the closing sentence says why.
3. The preview lists the old and new file, and then every item that will be
   changed. It also names anything it found but cannot change, such as a
   field that holds the file's number instead of its address. Its last line
   says whether Ctrl+Z can put things back. Press **Upload and Repoint**.
4. If your site has the Redirection plugin, QuillPress asks whether to **Add a
   Redirect** from the old address to the new one. Say yes if other websites,
   emails or search engines link to the old file. Without a redirect, those
   links stop working.

At the end you hear one sentence, such as "The file's address changes; QUILL
updated 4 places that used it. A redirect now sends the old address to the
new one. The old file is still in the library."

Changed your mind? If you kept the old file, Ctrl+Z points every item back
at it. The new file stays in the library, and you can delete it if you like.
If you deleted the old file, there is nothing to point back at, so Ctrl+Z
says this cannot be undone rather than breaking your pages.

## Editing a picture on the site

In the Workbench, **Edit Picture...** on a picture's context menu turns,
flips, crops or scales it, and **Regenerate Sizes** remakes its smaller
copies so the theme shows the change everywhere. The Media Library section
above describes both.

## Alternative text for the whole site

In the Workbench, **Media > Without Alt Text** lists every picture on one
site that has no alternative text, and **Needs My Attention > Accessibility**
lists them for every site. Alt+Enter on one opens its alternative text and
caption. Select several to change them on one sheet.

## Hearing what a sighted visitor sees

**Visual Review...** tells you what a sighted visitor sees on a published
page. In the Workbench, select a published post or page, press the
Applications key and choose **Visual Review...**.

1. QuillPress opens the public page in Microsoft Edge, or Chrome if Edge is
   missing, hidden in the background, at a desktop width and at a phone
   width.
2. It measures every picture: its size, whether it spills out of the page,
   whether it loaded, and its alternative text.
3. It tells you what it would send to your AI, and sends it only if you say
   yes.

The report starts with anything you should know, such as unpublished
changes not being in it, then the review, then the measurements. Each
finding is labelled as likely a problem, a design choice, or worth checking.
QuillPress never downloads a browser.

Visual Review works on published pages. A draft can only be opened by
someone signed in to WordPress in a browser, so QuillPress explains that
instead.

## Tidying the library

**Media > Housekeeping**, in the Workbench, finds files that are not used
anywhere, files uploaded twice, very large files, and sound or video with no
captions or transcript.

1. Arrow to a finding and read it.
2. Choose **Show Where It Is Used** on its context menu. It lists every page
   that uses or links to the file. A file you thought was unused sometimes
   turns out to be the logo.
3. To tidy it away, choose **Move to Trash...**, which shows you where it is
   used again before it asks.

Nothing is deleted for good from Housekeeping. Most sites keep no Trash for
media, and then QuillPress says so and leaves the file alone. Delete Permanently
on the file's row in Media does that, after you confirm.

## Posting from the other QuillVille apps

Three other apps in the family can send things to your site, through the
same saved sites:

- **QUILL Cast** can post an episode you have downloaded, with its player,
  show notes, chapters and transcript: **Episode > Post This Episode to
  WordPress...**.
- **QUILL Studio** can post a finished recording the same way, from its
  **WordPress** menu: **Post an Episode to WordPress...**.
- **Quill Converter** can upload the files it made straight to your Media
  Library: **File > Upload to WordPress...**.

Cast and Studio write a local WordPress draft, so you can read it over
before sending. In QuillPress it is under **WordPress > Open Local
Draft...** (Ctrl+Shift+D).

## Where to next

- Previous: [Chapter 4: Blocks made plain](wordpress-forms-04-blocks.html)
- Next: [Chapter 6: Comments, categories, tags, people and menus](wordpress-forms-06-comments-people-and-menus.html)
- [Contents](wordpress-forms-guide.html)
