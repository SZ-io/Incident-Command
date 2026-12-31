# Spec Delta

## MODIFIED Requirements

### Requirement: Checking an upload on the server
The server SHALL accept an uploaded picture only if it is at most 300 KB (307,200 bytes) and its first bytes are those of a PNG, JPEG or WebP file, whatever type the request claims. It SHALL NOT check what the picture shows. The size SHALL be checked before the login. A rejected upload SHALL leave the user's picture unchanged, and the profile page SHALL say why it was rejected.

#### Scenario: Size border
- **WHEN** Dana sends a JPEG of 307,201 bytes, and then one of 307,200 bytes
- **THEN** the first is rejected as too large, and the second is accepted

#### Scenario: Claimed type is wrong
- **WHEN** Dana sends an HTML or SVG file that is declared as `image/png`
- **THEN** it is rejected as an unsupported type

#### Scenario: Type comes from the bytes
- **WHEN** Dana sends a PNG file that is declared as `image/jpeg`
- **THEN** it is accepted, and is later served as `image/png`

#### Scenario: Empty upload
- **WHEN** Dana sends an empty upload
- **THEN** it is rejected as an unsupported type

#### Scenario: Upload without login
- **WHEN** a visitor who is not logged in sends a picture of 307,200 bytes, and then one of 307,201 bytes
- **THEN** the first is rejected as not logged in, and the second as too large

#### Scenario: Message for a picture that is too large
- **WHEN** the server rejects Dana's upload as too large
- **THEN** the profile page shows "This picture is too large. Choose a smaller one." and the old picture

#### Scenario: Message for another file
- **WHEN** the server rejects Dana's upload as an unsupported type
- **THEN** the profile page shows "The server did not accept this picture. Choose another one." and the old picture
