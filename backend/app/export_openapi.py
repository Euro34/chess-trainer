"""Print the OpenAPI schema as JSON, for generating the frontend's API types."""

import json
import sys

from app.main import create_app


def main() -> None:
	"""Write the schema to stdout without starting the server."""
	schema = create_app().openapi()
	json.dump(schema, sys.stdout, indent="\t", sort_keys=True)
	sys.stdout.write("\n")


if __name__ == "__main__":
	main()
