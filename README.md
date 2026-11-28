# TicketHub API

An asynchronous REST API for event ticketing built with FastAPI and SQLAlchemy 2.0. It supports user authentication, role-based access control (`user`, `organizer`, `admin`), event management, and a full ticket lifecycle with time-limited reservations.

## Architecture

The codebase follows a function-based **Router -> Service -> Repository** pattern:

- **Routers (`app/api/v1/`)**: Handle HTTP routing, request validation, rate limiting, and dependency injection.
- **Services (`app/services/`)**: Enforce business rules, ownership/role checks, and ticket state transitions.
- **Repositories (`app/repositories/`)**: Encapsulate async SQLAlchemy 2.0 queries and persistence.
- **Models & Schemas (`app/models/`, `app/schemas/`)**: Define database tables and Pydantic request/response contracts with offset pagination (`skip`, `limit`).

## Ticket Lifecycle

Tickets move through the following states:

`RESERVED` -> `PURCHASED` -> `CHECKED_IN`  
`RESERVED` / `PURCHASED` -> `CANCELLED`  
`RESERVED` -> `EXPIRED`

- **Reserve**: Places a temporary hold on a ticket (`reserved_until` in UTC) and decrements `available_tickets` on the event.
- **Purchase**: Confirms an active reservation into a paid ticket (`PURCHASED`).
- **Cancel**: Cancels a `RESERVED` or `PURCHASED` ticket and returns inventory back to the event.
- **Check-In**: Marks a `PURCHASED` ticket as `CHECKED_IN` (restricted to the event organizer or an admin).
- **Expiration**: Overdue reservations are expired lazily on ticket access/purchase and can also be swept in bulk by an admin.

## Tech Stack

- **Framework**: FastAPI
- **Database / ORM**: SQLite (aiosqlite) + Async SQLAlchemy 2.0
- **Validation**: Pydantic v2
- **Auth & Security**: OAuth2 password flow, JWT, SlowAPI rate limiting
- **Logging**: Console + rotating file logs (`logs/app.log`)

## Getting Started

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd tickethub-api