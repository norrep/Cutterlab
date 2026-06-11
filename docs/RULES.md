# Cutterlab Rules

## Never

- Never rewrite unrelated code
- Never change working geometry logic without validation
- Never mix cutter and stamp logic
- Never remove existing features silently
- Never introduce technical jargon in UI
- Never create massive files over 500 lines
- Never duplicate business logic
- Never create hidden side effects
- Never break backward compatibility

## Always

- Read existing files before editing
- Explain modifications before coding
- Modify one concern at a time
- Keep UI simple and calm
- Preserve working geometry functions
- Separate UI from geometry logic
- Use progressive disclosure for advanced settings
- Prioritize non-technical ceramic users

## UX Philosophy

The user should never feel like they are using CAD software.

The interface must feel:

- tactile
- simple
- reassuring
- creative
- immediate

The preview is the hero of the interface.

## Technical Philosophy

Geometry engines must remain isolated:

- cutter_[engine.py](http://engine.py)
- stamp_[engine.py](http://engine.py)

UI must not contain geometry code.

Avoid giant monolithic [app.py](http://app.py) files.