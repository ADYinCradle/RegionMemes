package dev.regionalmemes.humor;

import dev.regionalmemes.RegionalMemes;
import java.util.Comparator;
import java.util.function.Supplier;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.attachment.IAttachmentHolder;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;

final class WorldHumor {
    private static final DeferredRegister<AttachmentType<?>> ATTACHMENTS =
            DeferredRegister.create(NeoForgeRegistries.ATTACHMENT_TYPES, RegionalMemes.MOD_ID);
    private static final Supplier<AttachmentType<CompoundTag>> PLACED = ATTACHMENTS.register("protected_placements",
            () -> AttachmentType.builder(() -> new CompoundTag()).serialize(CompoundTag.CODEC.fieldOf("blocks")).build());

    static void register(IEventBus bus) {
        ATTACHMENTS.register(bus);
        Meme.registerSpecial(Humor.id("track_iron"), WorldHumor::trackIron);
        Meme.registerSpecial(Humor.id("remove_iron"), WorldHumor::removeIron);
        Meme.registerSpecial(Humor.id("protect_placement"), WorldHumor::protectPlacement);
        Meme.registerSpecial(Humor.id("shanxi_landscape"), ShanxiLandscape::decorate);
        Meme.registerSpecial(Humor.id("shanxi_collapse"), ShanxiLandscape::collapse);
        Meme.registerSpecial(Humor.id("graffiti_contact"), WorldHumor::graffitiContact);
    }

    static boolean terrain(BlockState state) {
        return state.getFluidState().isEmpty() && !state.hasBlockEntity()
                && (state.is(BlockTags.DIRT) || state.is(BlockTags.BASE_STONE_OVERWORLD) || state.is(Blocks.GRAVEL)
                    || state.is(Blocks.DIRT_PATH) || state.is(Blocks.SAND) || state.is(Blocks.RED_SAND)
                    || state.is(Blocks.SANDSTONE) || state.is(Blocks.RED_SANDSTONE)
                    || state.is(net.neoforged.neoforge.common.Tags.BlockItems.ORES_COAL.block()));
    }

    static boolean pavement(BlockState state) {
        return state.is(Blocks.COBBLESTONE) || state.is(Blocks.STONE_BRICKS) || state.is(Blocks.SMOOTH_STONE);
    }

    private static IAttachmentHolder chunk(ServerLevel level, BlockPos pos) {
        var chunk = ChunkPos.containing(pos);
        return level.getChunkSource().getChunkNow(chunk.x(), chunk.z());
    }

    private static void protectPlacement(Meme.Context context) {
        var chunk = chunk(context.level(), context.pos());
        if (chunk == null) return;
        var tag = chunk.getData(PLACED);
        tag.putBoolean(Long.toString(context.pos().asLong()), true);
        chunk.setData(PLACED, tag);
    }

    static boolean protectedBlock(ServerLevel level, BlockPos pos) {
        var chunk = chunk(level, pos);
        var data = chunk == null ? null : chunk.getExistingDataOrNull(PLACED);
        return data != null && data.contains(Long.toString(pos.asLong()));
    }

    private static void trackIron(Meme.Context context) {
        var state = context.block();
        if (state.is(Blocks.IRON_DOOR) && state.getValue(DoorBlock.HALF) == DoubleBlockHalf.UPPER) return;
        var key = context.rule().withPrefix("iron/");
        var pending = context.village().state(key);
        var chunkKey = Long.toString(ChunkPos.containing(context.pos()).pack());
        var blocks = pending.getCompoundOrEmpty(chunkKey);
        var entry = new CompoundTag();
        entry.putLong("day", MemeEvents.day(context.level()) + 1);
        entry.putString("block", BuiltInRegistries.BLOCK.getKey(state.getBlock()).toString());
        blocks.put(Long.toString(context.pos().asLong()), entry);
        pending.put(chunkKey, blocks);
        context.village().setState(key, pending);
        var schedule = context.village().state(context.rule().withPrefix("iron_schedule/"));
        if (entry.getLongOr("day", 0) < schedule.getLongOr("day", Long.MAX_VALUE)) {
            schedule.putLong("day", entry.getLongOr("day", 0));
            context.village().setState(context.rule().withPrefix("iron_schedule/"), schedule);
        }
    }

    private static void removeIron(Meme.Context context) {
        var level = context.level();
        var key = context.rule().withPrefix("iron/");
        var scheduleKey = context.rule().withPrefix("iron_schedule/");
        var schedule = context.village().state(scheduleKey);
        long day = MemeEvents.day(level);
        if (schedule.getLongOr("day", Long.MAX_VALUE) > day) return;
        var pending = context.village().state(key);
        int budget = 128;
        boolean changed = false;
        boolean stolen = false;
        for (var chunkKey : pending.keySet().stream().sorted().toList()) {
            var chunk = ChunkPos.unpack(Long.parseLong(chunkKey));
            if (level.getChunkSource().getChunkNow(chunk.x(), chunk.z()) == null) continue;
            var blocks = pending.getCompoundOrEmpty(chunkKey);
            for (var location : blocks.keySet().stream().sorted().toList()) {
                var record = blocks.getCompoundOrEmpty(location);
                if (record.getLongOr("day", Long.MAX_VALUE) > day) continue;
                var pos = BlockPos.of(Long.parseLong(location));
                var state = level.getBlockState(pos);
                var id = BuiltInRegistries.BLOCK.getKey(state.getBlock()).toString();
                if (id.equals(record.getStringOr("block", "")) || state.is(BlockTags.CAULDRONS)
                        && record.getStringOr("block", "").equals("minecraft:cauldron")) {
                    stolen |= level.removeBlock(pos, false);
                }
                blocks.remove(location);
                changed = true;
                if (--budget == 0) break;
            }
            if (blocks.isEmpty()) pending.remove(chunkKey);
            else pending.put(chunkKey, blocks);
            if (budget == 0) break;
        }
        if (changed) context.village().setState(key, pending);
        long next = pending.keySet().stream().map(pending::getCompoundOrEmpty)
                .flatMap(blocks -> blocks.keySet().stream().map(blocks::getCompoundOrEmpty))
                .mapToLong(block -> block.getLongOr("day", Long.MAX_VALUE)).min().orElse(Long.MAX_VALUE);
        if (next != schedule.getLongOr("day", Long.MAX_VALUE)) {
            if (next == Long.MAX_VALUE) schedule.remove("day");
            else schedule.putLong("day", next);
            context.village().setState(scheduleKey, schedule);
        }
        if (stolen) MemeEvents.remember(context, "scrap_available", Meme.Scope.VILLAGE, true);
    }

    private static void graffitiContact(Meme.Context context) {
        var level = context.level();
        var xinhua = Humor.id("xinhua");
        var nearest = level.getEntities(EntityTypes.VILLAGER, villager -> villager.isAlive() && !villager.isBaby()
                && Humor.regionOf(villager).filter(xinhua::equals).isPresent()
                && Villages.get(level).at(villager.blockPosition(), 0).isPresent()).stream()
                .min(Comparator.comparingDouble((Villager villager) -> villager.blockPosition().distSqr(context.pos()))
                        .thenComparing(Villager::getUUID));
        context.player().sendSystemMessage(Component.translatable("meme.regional_memes.r20.graffiti"));
        context.player().sendSystemMessage(nearest.map(villager -> {
            var pos = villager.blockPosition();
            return Component.translatable("meme.regional_memes.r20.contact", villager.getDisplayName(),
                    pos.getX(), pos.getY(), pos.getZ());
        }).orElseGet(() -> Component.translatable("meme.regional_memes.r20.no_contact")));
    }

    private WorldHumor() {}
}
