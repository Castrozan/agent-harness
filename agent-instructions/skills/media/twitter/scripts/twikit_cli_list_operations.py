from twikit_cli_authentication import get_client
from twikit_cli_serializers import (
    output_json,
    serialize_list,
    serialize_tweet,
    serialize_user,
)


async def command_lists(args):
    client = await get_client()
    try:
        user_lists = await client.get_lists(count=args.limit)
        output_json([serialize_list(user_list) for user_list in user_lists])
    except Exception as error:
        output_json({"error": f"Failed to fetch lists: {error}"})


async def command_list_search(args):
    client = await get_client()
    try:
        user_lists = await client.search_list(args.query, count=args.limit)
        output_json([serialize_list(user_list) for user_list in user_lists])
    except Exception as error:
        output_json(
            {
                "error": f"List search failed for '{args.query}': {error}",
                "query": args.query,
            }
        )


async def command_list_posts(args):
    client = await get_client()
    try:
        tweets = await client.get_list_tweets(args.list_id, count=args.limit)
        output_json([serialize_tweet(tweet) for tweet in tweets])
    except Exception as error:
        output_json(
            {
                "error": f"Failed to fetch posts for list {args.list_id}: {error}",
                "list_id": args.list_id,
            }
        )


async def command_list_members(args):
    client = await get_client()
    try:
        members = await client.get_list_members(args.list_id, count=args.limit)
        output_json([serialize_user(member) for member in members])
    except Exception as error:
        output_json(
            {
                "error": f"Failed to fetch members for list {args.list_id}: {error}",
                "list_id": args.list_id,
            }
        )


async def command_list_create(args):
    client = await get_client()
    try:
        user_list = await client.create_list(args.name, args.description, args.private)
        output_json(serialize_list(user_list))
    except Exception as error:
        output_json(
            {
                "error": f"Failed to create list '{args.name}': {error}",
                "name": args.name,
            }
        )


async def change_list_membership(args, client_method_name, status):
    client = await get_client()
    try:
        user = await client.get_user_by_screen_name(args.username)
        await getattr(client, client_method_name)(args.list_id, user.id)
        output_json(
            {"status": status, "list_id": args.list_id, "username": args.username}
        )
    except Exception as error:
        output_json(
            {
                "error": f"List {args.list_id} membership of {args.username} not {status}: {error}",
                "list_id": args.list_id,
                "username": args.username,
            }
        )


async def command_list_add_member(args):
    await change_list_membership(args, "add_list_member", "added")


async def command_list_remove_member(args):
    await change_list_membership(args, "remove_list_member", "removed")


def register_subcommands(subparsers):
    lists_parser = subparsers.add_parser("lists", help="Get your lists")
    lists_parser.add_argument("-n", "--limit", type=int, default=20)

    list_search_parser = subparsers.add_parser("list-search", help="Search lists")
    list_search_parser.add_argument("query", help="Search query")
    list_search_parser.add_argument("-n", "--limit", type=int, default=20)

    list_posts_parser = subparsers.add_parser("list-posts", help="Get list posts")
    list_posts_parser.add_argument("list_id", help="List ID")
    list_posts_parser.add_argument("-n", "--limit", type=int, default=20)

    list_members_parser = subparsers.add_parser("list-members", help="Get list members")
    list_members_parser.add_argument("list_id", help="List ID")
    list_members_parser.add_argument("-n", "--limit", type=int, default=20)

    list_create_parser = subparsers.add_parser("list-create", help="Create a list")
    list_create_parser.add_argument("name", help="List name")
    list_create_parser.add_argument(
        "--description", default="", help="List description"
    )
    list_create_parser.add_argument(
        "--private", action="store_true", help="Make the list private"
    )

    list_add_member_parser = subparsers.add_parser(
        "list-add-member", help="Add a user to a list"
    )
    list_add_member_parser.add_argument("list_id", help="List ID")
    list_add_member_parser.add_argument("username", help="X username")

    list_remove_member_parser = subparsers.add_parser(
        "list-remove-member", help="Remove a user from a list"
    )
    list_remove_member_parser.add_argument("list_id", help="List ID")
    list_remove_member_parser.add_argument("username", help="X username")


COMMAND_HANDLERS = {
    "lists": command_lists,
    "list-search": command_list_search,
    "list-posts": command_list_posts,
    "list-members": command_list_members,
    "list-create": command_list_create,
    "list-add-member": command_list_add_member,
    "list-remove-member": command_list_remove_member,
}
