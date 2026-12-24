{ lib, ... }:
{
  options = {
    command = lib.mkOption {
      type = lib.types.nullOr lib.types.str;
      default = null;
      description = "Launcher command for a stdio MCP server.";
    };
    args = lib.mkOption {
      type = lib.types.listOf lib.types.str;
      default = [ ];
      description = "Arguments passed to the stdio MCP server command.";
    };
    environment = lib.mkOption {
      type = lib.types.attrsOf lib.types.str;
      default = { };
      description = "Environment variables passed to the stdio MCP server.";
    };
    url = lib.mkOption {
      type = lib.types.nullOr lib.types.str;
      default = null;
      description = "Endpoint for a Streamable HTTP MCP server.";
    };
    headers = lib.mkOption {
      type = lib.types.attrsOf lib.types.str;
      default = { };
      description = "HTTP headers for a Streamable HTTP MCP server.";
    };
    startupTimeoutSeconds = lib.mkOption {
      type = lib.types.nullOr lib.types.ints.positive;
      default = null;
      description = "Startup timeout in seconds for the MCP server.";
    };
    bearerTokenFile = lib.mkOption {
      type = lib.types.nullOr lib.types.str;
      default = null;
      description = "Path to an agenix file whose value becomes the HTTP Authorization bearer token.";
    };
  };
}
