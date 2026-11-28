package main

import (
	"context"
	"database/sql"
	"fmt"
	"os"
	"time"

	"veloatlas/database/migrations"

	_ "github.com/jackc/pgx/v5/stdlib"
)

func main() {
	connectionString := os.Getenv("DATABASE_URL")
	if connectionString == "" {
		fmt.Fprintln(os.Stderr, "DATABASE_URL must be set")
		os.Exit(2)
	}
	db, err := sql.Open("pgx", connectionString)
	if err != nil {
		fmt.Fprintln(os.Stderr, "database configuration is invalid")
		os.Exit(1)
	}
	defer db.Close()

	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	if err := db.PingContext(ctx); err != nil {
		fmt.Fprintln(os.Stderr, "database is unavailable")
		os.Exit(1)
	}
	if err := migrations.Up(ctx, db); err != nil {
		fmt.Fprintln(os.Stderr, "database migration failed:", err)
		os.Exit(1)
	}
	fmt.Println("Database migrations are up to date.")
}
