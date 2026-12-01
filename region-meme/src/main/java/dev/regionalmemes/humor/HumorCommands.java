package dev.regionalmemes.humor;

import com.mojang.brigadier.suggestion.SuggestionProvider;
import java.util.Comparator;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.IdentifierArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.event.RegisterCommandsEvent;

final class HumorCommands {
    private static final SuggestionProvider<CommandSourceStack> REGIONS = (context, builder) ->
            SharedSuggestionProvider.suggestResource(Humor.regions(context.getSource().getLevel().registryAccess()).stream()
                    .map(region -> region.key().identifier()), builder);

    static void register(RegisterCommandsEvent event) {
        event.getDispatcher().register(Commands.literal("regional_memes")
                .requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS))
                .then(Commands.literal("village").executes(context -> inspect(context.getSource()))
                        .then(Commands.literal("set").then(Commands.argument("region", IdentifierArgument.id())
                                .suggests(REGIONS).executes(context -> set(context.getSource(), IdentifierArgument.getId(context, "region")))))
                        .then(Commands.literal("list").executes(context -> list(context.getSource()))))
                .then(Commands.literal("meme").then(Commands.literal("trigger")
                        .then(Commands.argument("id", IdentifierArgument.id())
                                .suggests((context, builder) -> SharedSuggestionProvider.suggestResource(
                                        HumorData.memes.keySet(), builder))
                                .executes(context -> trigger(context.getSource(), IdentifierArgument.getId(context, "id")))))));
    }

    private static Village here(CommandSourceStack source) {
        return Humor.villageAt(source.getLevel(), BlockPos.containing(source.getPosition())).orElse(null);
    }

    private static int inspect(CommandSourceStack source) {
        var village = here(source);
        if (village == null) return failure(source, "no_village");
        source.sendSuccess(() -> description(source, village), false);
        return 1;
    }

    private static int set(CommandSourceStack source, Identifier id) {
        var village = here(source);
        if (village == null) return failure(source, "no_village");
        if (!village.setRegion(source.getLevel(), id)) return failure(source, "unknown_region");
        source.sendSuccess(() -> description(source, village), true);
        return 1;
    }

    private static int list(CommandSourceStack source) {
        var list = Villages.get(source.getLevel()).list();
        source.sendSuccess(() -> Component.translatable("meme.regional_memes.command.count", list.size()), false);
        for (var village : list) source.sendSuccess(() -> description(source, village), false);
        return list.size();
    }

    private static Component description(CommandSourceStack source, Village village) {
        var region = village.definition(source.getLevel()).map(Region::displayName)
                .orElseGet(() -> Component.literal(village.region().toString()));
        return Component.translatable("meme.regional_memes.command.village", village.name(), region,
                Component.translatable("meme.regional_memes.tier." + village.tier().getSerializedName()),
                village.id().structure().toString(), village.id().start().x(), village.id().start().z());
    }

    private static int trigger(CommandSourceStack source, Identifier id) throws com.mojang.brigadier.exceptions.CommandSyntaxException {
        var village = here(source);
        if (village == null) return failure(source, "no_village");
        var player = source.getPlayerOrException();
        var level = source.getLevel();
        var speaker = level.getEntitiesOfClass(Villager.class, new AABB(player.blockPosition()).inflate(16),
                        villager -> villager.isAlive() && village.contains(villager.blockPosition(), 0)).stream()
                .min(Comparator.comparingDouble(player::distanceToSqr)).orElse(null);
        if (!MemeEvents.manual(id, level, village, player, speaker)) return failure(source, "not_triggered");
        source.sendSuccess(() -> Component.translatable("meme.regional_memes.command.triggered", id.toString()), false);
        return 1;
    }

    private static int failure(CommandSourceStack source, String key) {
        source.sendFailure(Component.translatable("meme.regional_memes.command." + key));
        return 0;
    }

    private HumorCommands() {}
}
