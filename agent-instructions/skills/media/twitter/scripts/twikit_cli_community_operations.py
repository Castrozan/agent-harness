from twikit_cli_authentication import get_client
from twikit_cli_serializers import output_json, serialize_community, serialize_tweet

COMMUNITY_TWEET_TYPES = {"top": "Top", "latest": "Latest", "media": "Media"}


def serialize_community_member(member):
    return {
        "id": member.id,
        "name": member.name,
        "username": member.screen_name,
        "url": f"https://x.com/{member.screen_name}",
    }


async def command_community_search(args):
    client = await get_client()
    try:
        communities = await client.search_community(args.query)
        output_json([serialize_community(community) for community in communities])
    except Exception as error:
        output_json(
            {
                "error": f"Community search failed for '{args.query}': {error}",
                "query": args.query,
            }
        )


async def command_community(args):
    client = await get_client()
    try:
        community = await client.get_community(args.community_id)
        output_json(serialize_community(community))
    except Exception as error:
        output_json(
            {
                "error": f"Failed to fetch community {args.community_id}: {error}",
                "community_id": args.community_id,
            }
        )


async def command_community_posts(args):
    client = await get_client()
    try:
        tweets = await client.get_community_tweets(
            args.community_id, COMMUNITY_TWEET_TYPES[args.type], count=args.limit
        )
        output_json([serialize_tweet(tweet) for tweet in tweets])
    except Exception as error:
        output_json(
            {
                "error": f"Failed to fetch posts for community {args.community_id}: {error}",
                "community_id": args.community_id,
            }
        )


async def command_community_search_posts(args):
    client = await get_client()
    try:
        tweets = await client.search_community_tweet(
            args.community_id, args.query, count=args.limit
        )
        output_json([serialize_tweet(tweet) for tweet in tweets])
    except Exception as error:
        output_json(
            {
                "error": f"Search failed for '{args.query}' in community {args.community_id}: {error}",
                "community_id": args.community_id,
                "query": args.query,
            }
        )


async def command_community_members(args):
    client = await get_client()
    try:
        members = await client.get_community_members(
            args.community_id, count=args.limit
        )
        output_json([serialize_community_member(member) for member in members])
    except Exception as error:
        output_json(
            {
                "error": f"Failed to fetch members for community {args.community_id}: {error}",
                "community_id": args.community_id,
            }
        )


async def command_communities_timeline(args):
    client = await get_client()
    try:
        tweets = await client.get_communities_timeline(count=args.limit)
        output_json([serialize_tweet(tweet) for tweet in tweets])
    except Exception as error:
        output_json({"error": f"Failed to fetch communities timeline: {error}"})


async def command_community_join(args):
    client = await get_client()
    try:
        await client.join_community(args.community_id)
        output_json({"status": "joined", "community_id": args.community_id})
    except Exception as error:
        output_json(
            {
                "error": f"Failed to join community {args.community_id}: {error}",
                "community_id": args.community_id,
            }
        )


def register_subcommands(subparsers):
    community_search_parser = subparsers.add_parser(
        "community-search", help="Search communities"
    )
    community_search_parser.add_argument("query", help="Search query")

    community_parser = subparsers.add_parser("community", help="Get community by ID")
    community_parser.add_argument("community_id", help="Community ID")

    community_posts_parser = subparsers.add_parser(
        "community-posts", help="Get community posts"
    )
    community_posts_parser.add_argument("community_id", help="Community ID")
    community_posts_parser.add_argument("-n", "--limit", type=int, default=20)
    community_posts_parser.add_argument(
        "-t", "--type", choices=["top", "latest", "media"], default="top"
    )

    community_search_posts_parser = subparsers.add_parser(
        "community-search-posts", help="Search posts in a community"
    )
    community_search_posts_parser.add_argument("community_id", help="Community ID")
    community_search_posts_parser.add_argument("query", help="Search query")
    community_search_posts_parser.add_argument("-n", "--limit", type=int, default=20)

    community_members_parser = subparsers.add_parser(
        "community-members", help="Get community members"
    )
    community_members_parser.add_argument("community_id", help="Community ID")
    community_members_parser.add_argument("-n", "--limit", type=int, default=20)

    communities_timeline_parser = subparsers.add_parser(
        "communities-timeline", help="Communities timeline"
    )
    communities_timeline_parser.add_argument("-n", "--limit", type=int, default=20)

    community_join_parser = subparsers.add_parser(
        "community-join", help="Join a community"
    )
    community_join_parser.add_argument("community_id", help="Community ID")


COMMAND_HANDLERS = {
    "community-search": command_community_search,
    "community": command_community,
    "community-posts": command_community_posts,
    "community-search-posts": command_community_search_posts,
    "community-members": command_community_members,
    "communities-timeline": command_communities_timeline,
    "community-join": command_community_join,
}
