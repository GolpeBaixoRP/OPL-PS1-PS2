'Created by Dekkit, August 2017
'This script sends keystrokes to the CDMage Beta 5 - use or modify as you wish.
'
'It opens up the .cue file and then saves it with an appended name.
'CDmage does a great job of merging cd images in the .cue/bin format that have multiple .bins files
'
'This was intended to support some of the work required to get PS1 game images into a format that can better
'support the homebrew app POPStarter (an emulator that runs PS1 games on PS2).
' This .vbs script is intended to be called by another batch file.
'
' Pending on the nature of the size of the files, you may need to adjust the timers.
'
' Usage:  batch_cdmage.vbs <filename of .cue file>

Set WshShell = WScript.CreateObject("WScript.Shell")

' Start CDMage.exe
WshShell.Run "CDMage.exe """ & WScript.Arguments.Item(0) & """"

'Select, or bring Focus to a window named CDImage
WshShell.AppActivate "CDMage B5"

' Wait for x seconds to ensure the image has loaded
WScript.Sleep 5000

'Select, or bring Focus back to window named CDImage B5
WshShell.AppActivate "CDMage B5"
WshShell.SendKeys "^s"
WScript.Sleep 500
WshShell.SendKeys "{HOME}"
WshShell.SendKeys WshShell.CurrentDirectory & "\MERGED_"

WScript.Sleep 500

'Select, or bring Focus back to window named CDImage B5
WshShell.AppActivate "CDMage B5"
WshShell.SendKeys "{ENTER}"
WshShell.SendKeys "{ENTER}"

'Wait for x seconds to hit the ok button - allow save to complete
WScript.Sleep 22500

'Select, or bring Focus back to window named CDImage B5 - to hit the done button and get out
WshShell.AppActivate "CDMage B5"
WshShell.SendKeys "{ENTER}"
WshShell.SendKeys "%{F4}"