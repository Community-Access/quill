; AutoHotkey hotstrings in the documented format.
; Source: https://www.autohotkey.com/docs/v2/Hotstrings.htm
#Requires AutoHotkey v2.0
#Include shared.ahk

::btw::by the way
:C:AHK::AutoHotkey ; a trailing comment
::sig::Kind regards,{Enter}Sam
:R:raw::Hello! {Enter} stays
:T:txt::C++ is fine here
::semi::a `; b
::brace::{{}x{}}
::paren::(){Left}
::bang::Wow!
::keys::Press {Home} now
:X:mb::MsgBox "hi"
:?:ing::ING
:*O:omit::omitted
:B0:keep::kept

::para::
(
First line
  Indented line
)

::lt::
(LTrim
    Trimmed one
    Trimmed two
)

::code1::
MsgBox "This runs code"
return

::code2::
{
    MsgBox "So does this"
}

/*
::hidden::inside a block comment
*/

#Hotstring C
::Case::Default case sensitive
#Hotstring C0

#HotIf WinActive("ahk_exe outlook.exe")
::mail::Sent from Outlook
#HotIf

#HotIf WinActive("Untitled - Notepad")
::np::Notepad only
#HotIf

^j::Send "not a hotstring"
::after::still found
