# Changelog

## Version 3.5
**Date:** 3-12-2026

### Added
1. Extended likes and dislikes functionality to additional sections on the second page.

### Fixed
1. Fixed the likes and dislikes bug affecting reaction counts on the homepage.

### Improved
1. Updated the Top News section UI with a redesigned layout.

### Removed
1. Removed the global loader from the search bar to prevent unnecessary loading delays.
## Version 3.4
**Date:** 1-12-2026

### Added
1.Added views
2.Added reactions which include likes and dislike

### improved
1.Improved the top section by fetcing it by
(views/2)+likes-(dislikes/2)
## Version 3.3
**Date:** 28-11-2026

### Fixed / Improved
1. Improved the article page layout and fixed responsiveness issues affecting the three-dot menu on mobile devices.
2. Improved article navigation and authentication handling for signed-out users attempting to save articles.
3. Updated the Google login flow to redirect readers back to the article they were viewing after authentication.
4. Improved the dashboard article cards by integrating article actions into the existing news layout.
5. Refined the article interaction interface for desktop and mobile screens.

### Added
1. Added a three-dot article menu to the article page and dashboard news cards.
2. Added a Share Article feature for copying article links.
3. Added a Print / Download feature, allowing readers to print articles or save them as PDF through the browser.
4. Added a Save Article feature connected to the saved-articles backend.
5. Integrated saved-article functionality with the reader account system.
6. Added sign-in prompts for readers who attempt to save articles while signed out.
7. Added responsive article menus designed for both desktop and mobile devices.

### Development Notes
1. Completed the planned Version 3.3 article interaction interface.
2. Like / Dislike functionality and article view tracking have been moved to Version 3.4, where the database integration and interaction logic will be implemented.
## Version 3.2
**Date:** 25-11-2026

### Fixed / Improved
1. Fixed authentication bugs and connected Flask sessions with the navigation system.
2. Reworked the profile system to support persistent name updates through Supabase Auth.
3. Fixed the logout functionality and improved account navigation.
4. Improved authentication compatibility across desktop and Android.
5. Completed production-level testing and mobile compatibility checks for the authentication system.

### Added
1. Created a dedicated authentication module (`auth/auth.py`) to separate authentication and profile routes from the main `app.py` file.
2. Added a Reader Profile page with account information and profile management.
3. Added a Subscriber Center page for signed-out users, providing information about account benefits and Google sign-in.
4. Integrated a functional newsletter subscription system into the footer.
5. Connected newsletter subscriptions to Supabase for email storage.
6. Added duplicate subscription detection and subscriber reactivation.
7. Added subscription success and error notifications.

## Version 3.1
**Date:** 24-11-2026

### Added
1. Added a global loading animation.
2. Integrated live Reliance market indices.

### Fixed / Improved
1. Improved website responsiveness across devices.
2. Made weather information dynamic and city-based.

### Removed
1. Removed hardcoded market indices.
2. Removed hardcoded weather information.
## Version 3.0

### Date
16-11-2026

### Added
1. Added dedicated news sections and topic-based discovery.
2. Added Trending Topic Desks.
3. Added Financial Intelligence Desk.
4. Added market index displays.
5. Added weather information.
6. Added Bureau section.

### Changed
1. Rebranded the website from Sloth Newz to SLOTH NEWS.
2. Redesigned the homepage with a newsroom-style layout.
3. Redesigned individual article pages.
4. Improved navigation and content organization.
5. Updated the overall visual identity and presentation.

---
## Version 2.5

### Date
16-9-2026

### Added
1. Added article tags and tag-based filtering.
2. Finance article generation is now working.
3. Finance articles now support tags.

### Fixed
1. Restored the tags functionality that was removed/lost from Version 1.
2. Fixed the finance pipeline database insertion issue.
3. Updated the finance pipeline to use the shared OpenRouter configuration.

### Changes

1. The news pipeline now generates 4 articles per run.
2. The finance pipeline now generates 6 articles per run.
---

## Version 2.1

### Date
13-8-2026

### Fixed
1. Navbar all links are working.
2. Worked on the Crypto page.

### Added
1. About Us page has been added.
2. Added AI image generation for news articles.
3. Added password protection for running the news pipeline.
4. Added individual article pages.
5. Added Supabase Storage for storing article images.

### Fixed
1. Fixed homepage UI issues.
2. Fixed routing issues.
3. Fixed API issues.

### Changed
1. Reduced article generation from 6 articles at a time to 3 articles at a time.
2. Tag schema from V1 was lost and had not yet been recreated, so tag-based filtering was temporarily unavailable.

### Added
1. Added article tags and tag-based filtering.
2. Finance article generation is now working.
3. Finance articles now support tags.

### Fixed
1. Restored the tags functionality that was removed/lost from Version 1.
2. Fixed the finance pipeline database insertion issue.
3. Updated the finance pipeline to use the shared OpenRouter configuration.

### Changes

1. The news pipeline now generates 4 articles per run.
2. The finance pipeline now generates 6 articles per run.
---

## Version 2.1

### Date
13-8-2026

### Fixed
1. Navbar all links are working.
2. Worked on the Crypto page.

### Added
1. About Us page has been added.
2. Added AI image generation for news articles.
3. Added password protection for running the news pipeline.
4. Added individual article pages.
5. Added Supabase Storage for storing article images.

### Fixed
1. Fixed homepage UI issues.
2. Fixed routing issues.
3. Fixed API issues.

### Changed
1. Reduced article generation from 6 articles at a time to 3 articles at a time.
2. Tag schema from V1 was lost and had not yet been recreated, so tag-based filtering was temporarily unavailable.