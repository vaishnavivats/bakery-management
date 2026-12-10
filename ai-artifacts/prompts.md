# Prompts used

I used Claude (Anthropic) as a coding assistant. Below are the main prompts, lightly cleaned up. The originals were in Hinglish.

1. "Read the Schneider Electric assignment doc (Bakery Management Application) and summarise the requirements."
2. "Build the assignment in Django + DRF. Keep the code simple and easy for me to understand and explain. Test that all the APIs work."

## What the AI did

- Proposed the app split (accounts / catalog / orders) and the data model in `design-notes.md`.
- Wrote the first version of the models, services, views, tests, Docker setup, README and Postman collection.

## What I did

- Reviewed every file and ran the test suite locally and in Docker.
- Checked the business rules against the assignment: recipe percentages, stock rollback, and that customers can't reach admin APIs or other customers' orders.
- Made the final decisions recorded in `plan.md`.
