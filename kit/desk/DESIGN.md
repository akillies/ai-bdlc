---
name: AI-BDLC Desk
description: A 1992 desktop in a browser, through which a business owner sets a business up and runs it.
colors:
  desktop-teal: "#008080"
  face-grey: "#c0c0c0"
  shadow-grey: "#808080"
  highlight-white: "#ffffff"
  ink-black: "#000000"
  title-navy: "#000080"
  stop-maroon: "#800000"
  signal-red: "#ff0000"
  mark-green: "#008000"
  brass-olive: "#808000"
  balloon-yellow: "#ffff00"
  icon-blue: "#0000ff"
  icon-lime: "#00ff00"
typography:
  face: '"MS Sans Serif", Arial, Helvetica, sans-serif'
  fixed: '"Fixedsys", "Courier New", monospace'
  sizes-px: [12, 13, 15, 28]
spacing-px: [4, 8, 16, 24]
---

# Design

The desk is drawn in the manner of a desktop from 1992. Each rule below is a decision. A check that reads one of them as a fault is answered here.

## Named rules

**Sixteen colours.** Every colour on the page comes from the sixteen colour VGA palette listed above. There are no tints and no blends. The one texture is a two colour pattern, used where the original used one: the progress bar in Setup and the track of a scroll bar. The page loads no image, so it draws those two, and the arrows of a scroll bar, with CSS gradients that have hard stops and no blend. A design check may report the dither as decorative stripes. It is intended.

**Square and flat.** No rounded corner and no drop shadow anywhere. Depth is shown by a bevel only: one pixel of white on the top and left of a raised control, one pixel of dark grey on the bottom and right, and the reverse when it is pressed or sunken.

**One typeface, fixed sizes.** Labels and buttons are bold at 13 pixels. Body text in white fields is regular weight. A fixed pitch face is used only for the AI Terminal and for the command a button will run. Sizes are in pixels and do not scale with the window.

**Tight title bars.** A title bar is 20 pixels high with its text centred, and its buttons meet its edge. A design check may report this as cramped padding. It is the period's form and it stays. Group titles and every other bordered container keep an inset of at least 4 pixels.

**A rhythm on four.** Spacing is 4 pixels inside a control, 8 between related controls, 16 between groups and 24 around the content of a dialog.

**The active window is navy.** The window in use has a navy title bar with white text. Every other window has a white title bar with black text. Nothing else marks the active window.

**Focus is a dotted rectangle.** The control that has the keyboard shows a one pixel dotted rectangle, inside the edge of a button and just outside the edge of a field. A menu item that has the keyboard is navy with white text, as a selected icon's label is. The default button of a dialog has a second black border.

**Fields are sunken and white.** Anything a person types into is white with a sunken bevel. Anything the desk reports is on grey.

**Red is for Stop.** Maroon and red appear on the Stop program and its icon, and as one colour inside other icons. They are not used for emphasis elsewhere. The count on the Brief icon and on Needle is navy.

**Yellow is for Needle.** The helper's balloon is the only yellow surface. It is square, with a black border and a small tail. Yellow also appears as one of the colours inside an icon, as brass does on Needle. A caution in a window is a white box with a black border.

## Components

- **Window.** Frame, title bar with control menu box, minimize and maximize buttons, optional menu bar, body, optional status bar. Movable, resizable from every edge and corner, and moved and sized from the control menu with the arrow keys. Scroll bars are 16 pixels wide with an arrow button at each end.
- **Program group.** A window inside Program Manager that holds icons.
- **Icon.** 32 pixels, drawn from rectangles in the sixteen colours, with a label beneath. A selected icon's label is navy with white text.
- **Button.** Raised bevel, bold label, at least 25 pixels high. The Stop button is larger, at 54.
- **Group box.** A one pixel etched border with its title set into the top edge.
- **Dialog.** A window with no menu bar, its buttons at the bottom right, Enter for the default button and Escape to cancel.
- **Command line.** A sunken white strip in fixed pitch, shown beside every button that changes something.
- **Setup screen.** Full window in navy, one dialog in the centre, a progress bar at the bottom left and the keys along the bottom edge.
- **Balloon.** Needle's speech: one sentence, one button that opens a program, and a field for a question where a model is connected.

## Needle

The helper is a character, and the one place the desk allows charm. It is drawn on a grid of 32 by 32 from rows of rectangles, in the palette, and shown at 64 pixels. The rules for it:

- **Round and simple.** A round brass case, a ring on top and two small feet. One shape reads at a glance.
- **Large eyes.** Two tall solid black eyes, each about a third of the height of the face, with a large white highlight at the upper left and a small one below. The eyes carry the expression.
- **A clear face.** A short smile and a spot of red on each cheek. Nothing else is drawn on the face, and the marker rides the rim so that it never crosses the eyes.
- **It looks where it points.** The red marker turns toward the program Needle recommends, and the eyes shift one square the same way.
- **Small motion.** It blinks about every six seconds and dips two pixels when pressed. Where the system asks for reduced motion, it does neither and the marker does not swing.
- **Original.** It copies no existing character.

## What the desk does not use

Cards, pills, badges with rounded ends, gradients, glass, shadows, icon fonts, emoji, animation other than Needle's own (the swing of its marker, a blink and a small dip when pressed), and any colour outside the palette.
