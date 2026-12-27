# CampusTrack 2.0 — Smart QR Attendance Specification

**Status:** First working prototype prepared; production rollout not yet approved.  
**Parent project:** CampusTrack student and attendance management  
**Product direction:** Teacher-controlled, rotating QR attendance for classrooms with a smartboard, projector or digital display.

## 1. Confirmed product decisions

| Decision | Agreed behaviour |
| --- | --- |
| Student scan | The student's normal phone camera scans the QR and opens a CampusTrack check-in link. |
| Student action | If already signed in, opening the link submits attendance automatically; no separate Mark Attendance button. The phone OS may still require a tap to open the detected link. |
| Default attendance window | 10 minutes. The teacher can change the duration for a session. |
| QR rotation | The QR displayed on screen refreshes every 20 seconds. |
| QR expiry | Each signed QR token is accepted for up to 30 seconds from its signed time slot, providing a short overlap at rotation boundaries. |
| Security level | Balanced: authenticated student account, one registered browser/device key, active-session validation, enrolment check, duplicate prevention and audit events. |

## 2. Primary workflows

### Teacher

1. Sign in to the teacher dashboard.
2. Select an assigned course, semester, subject and classroom.
3. Start attendance with a 10-minute default window (duration is configurable).
4. Display the generated QR on the classroom smartboard/projector.
5. Watch the present count and student check-ins update live.
6. End the session manually or let it expire automatically.

Starting another session for the same class closes the previous active session.

### Student

1. Sign in to CampusTrack on the phone's normal browser before class.
2. Open the phone camera and scan the teacher's current QR.
3. Open the displayed CampusTrack link.
4. CampusTrack validates the signed token, login, device binding, active session and class enrolment.
5. Attendance is recorded once and the student sees a confirmation page.

A phone camera/operating system may require a tap to open the detected link; the website cannot silently force a phone to open a URL. Once the check-in page opens, no extra attendance button is required for a signed-in student.

## 3. QR token design

- QR tokens are minted by the server, not trusted from browser-generated timestamps.
- Token payload contains only an attendance session identifier and a 20-second time slot; it contains no student phone number or other personal data.
- Server signs the payload with HMAC-SHA256 using a persistent deployment secret.
- QR image refreshes every 20 seconds.
- Token is accepted for up to 30 seconds from its signed time slot to reduce failures at a rotation boundary.
- Session must still be active and current time must be inside the teacher's attendance window.
- A unique database constraint on (session_id, student_id) prevents duplicate records, including concurrent requests.

## 4. Attendance validation rules

Reject a check-in when:
- QR signature is invalid or the token has expired.
- The session has ended or the attendance window has expired.
- The account is not a student account.
- The student is not enrolled in the selected class.
- The request has failed the CSRF/security check.

For a repeated scan by the same student in the same session, return an "Already marked" confirmation without creating a second record.

## 5. Initial technical architecture

| Layer | Initial implementation |
| --- | --- |
| Teacher interface | Responsive browser dashboard |
| Student experience | Mobile-friendly check-in page opened by the phone camera |
| Backend | Python FastAPI |
| Database | SQLite for local/pilot prototype |
| QR image | Server-side QR generation |
| Identity | Password login, opaque server-side session cookie, first-login device key |
| Session control | Teacher-created session with configurable expiry |
| Live updates | Dashboard polls session status and attendance records |
| Production target | PostgreSQL, HTTPS, production ASGI deployment, managed secrets and backups |

### Initial data entities

- **Users:** teacher/student role, login name, password hash and active state.
- **Students:** roll number, name, course, semester and phone contact.
- **Classes:** course, semester, subject, room and assigned teacher.
- **Enrollments:** students belonging to a class.
- **Attendance sessions:** class, teacher, start, expiry and status.
- **Attendance records:** one Present record per student and session.
- **Auth sessions:** hashed opaque login tokens with expiry.
- **Audit logs:** login, session start/close, device registration, check-in and duplicate scan events.

## 6. Proxy-attendance threat and limitations

A rotating QR narrows the time in which an old photo can be reused, but **a photo of a currently valid QR can still be forwarded and scanned before it expires**. QR possession alone does not prove physical classroom presence.

Balanced protections:
- Student authentication.
- One registered browser/device key per student account.
- Short-lived server-signed QR token.
- Session and class-enrolment checks.
- Duplicate prevention.
- Teacher-visible live check-in list and audit trail.

The browser device key is a practical deterrent, not hardware-backed identity. A technically capable user may copy it. The prototype does not yet prove phone-number ownership through SMS OTP.

Recommended next protections:
1. Real phone verification through an SMS OTP provider.
2. Administrator-controlled device reset and account recovery.
3. Rate limits and suspicious-device/account monitoring.
4. Optional unpredictable in-class confirmation QR during longer sessions.
5. Teacher correction and exception review workflow.

Campus Wi-Fi can be supplementary evidence, but it is not proof of presence in a specific room. Facial recognition is not part of the initial design.

## 7. Deployment requirements

- Local phone scanning requires the QR's URL to point to the teacher computer's LAN address, not 127.0.0.1.
- A real college deployment must use HTTPS and a stable public hostname.
- Store the HMAC signing secret in a secret manager/environment configuration; never commit it.
- Use a production ASGI server/reverse proxy, PostgreSQL, role-based permissions, rate limiting, backups and tested restore procedures.
- Publish a clear student privacy notice; collect only data needed for attendance and define retention/deletion policies.
- Do not use demo accounts or fictional seed records as real student identities.

## 8. Delivery milestones

| Milestone | Scope | State |
| --- | --- | --- |
| V2 prototype | Teacher login, assigned class, 10-minute sessions, 20-second rotating QR, camera-opened check-in, student login, device key, duplicate prevention, live count and audit events | Prototype implementation prepared |
| Identity/admin | Real SMS OTP, account provisioning, roles, device recovery and password reset | Not implemented |
| Attendance integrity | Unpredictable in-class confirmation, late window, teacher correction, anomaly review and rate limits | Planned |
| College operations | Academic years, departments, timetable, multi-class reporting, exports and notifications | Planned |
| Production readiness | PostgreSQL migration, HTTPS deployment, secret management, monitoring, backups, data retention and security review | Planned |

## 9. Pilot acceptance criteria

The first classroom pilot should not be accepted until:
- A teacher can start and close an attendance session.
- The display rotates QR codes on schedule.
- A signed-in enrolled student scans using a normal phone camera and gets one Present record.
- An expired or altered QR is rejected.
- An unenrolled account is rejected.
- A second scan does not create another record.
- A student account cannot attend from a different unapproved browser/device.
- Teacher live counts match the stored attendance records.
- The team tests poor connectivity, adjacent classrooms, phone/browser differences and QR photo forwarding.
- Teachers can correct genuine mistakes and every correction is auditable.
