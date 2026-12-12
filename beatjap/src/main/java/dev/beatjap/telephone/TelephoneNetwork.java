package dev.beatjap.telephone;

import com.mojang.serialization.Codec;
import dev.beatjap.Beatjap;
import dev.beatjap.recruit.CombatRecord;
import dev.beatjap.telephone.TelephoneDirectory.Entry;
import dev.beatjap.telephone.TelephoneDirectory.Owner;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CompletableFuture;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.GlobalPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.BlockTags;
import net.minecraft.util.StringUtil;
import net.minecraft.util.TriState;
import net.minecraft.util.Util;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.dimension.DimensionType;
import net.minecraft.world.level.portal.TeleportTransition;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.common.ModConfigSpec;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.network.PacketDistributor;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;

public final class TelephoneNetwork {
    public static final int MAX_NAME_LENGTH = 50;

    private enum Visibility { PUBLIC, PRIVATE }

    private static final ModConfigSpec.Builder CONFIG = new ModConfigSpec.Builder();
    private static final ModConfigSpec.EnumValue<Visibility> VISIBILITY = CONFIG
            .comment("PUBLIC allows all players. PRIVATE allows the owner and their scoreboard team.")
            .defineEnum("visibility", Visibility.PRIVATE);
    private static final ModConfigSpec.IntValue COOLDOWN = CONFIG.comment("Seconds between successful calls.")
            .defineInRange("cooldownSeconds", 30, 0, Integer.MAX_VALUE);
    private static final ModConfigSpec.IntValue FOOD_COST = CONFIG.comment("Food points charged per successful call.")
            .defineInRange("foodCost", 2, 0, 20);
    private static final ModConfigSpec.BooleanValue CROSS_DIMENSION = CONFIG
            .define("allowCrossDimension", true);
    private static final ModConfigSpec SPEC = CONFIG.build();

    private static final DeferredRegister<AttachmentType<?>> ATTACHMENTS =
            DeferredRegister.create(NeoForgeRegistries.Keys.ATTACHMENT_TYPES, Beatjap.MOD_ID);
    private static final DeferredHolder<AttachmentType<?>, AttachmentType<Long>> READY_AT =
            ATTACHMENTS.register("telephone_ready_at", () -> AttachmentType.builder(() -> 0L)
                    .serialize(Codec.LONG.fieldOf("tick")).copyOnDeath().build());

    private TelephoneNetwork() {}

    public static void register(IEventBus bus, ModContainer container) {
        ATTACHMENTS.register(bus);
        container.registerConfig(ModConfig.Type.SYNCED, SPEC, "beatjap-telephone-server.toml");
        bus.addListener(TelephonePackets::register);
        NeoForge.EVENT_BUS.addListener(TelephoneNetwork::allowSneakUse);
    }

    private static void allowSneakUse(PlayerInteractEvent.RightClickBlock event) {
        if (event.getEntity().isShiftKeyDown() && event.getLevel().getBlockState(event.getPos()).getBlock() instanceof TelephoneBlock) {
            event.setUseBlock(TriState.TRUE);
        }
    }

    private static String cleanName(String raw) {
        return StringUtil.truncateStringIfNecessary(StringUtil.filterText(raw).strip(), MAX_NAME_LENGTH, false).strip();
    }

    static boolean connect(ServerLevel level, TelephoneBlockEntity telephone, String rawName) {
        String name = cleanName(rawName);
        if (name.isEmpty()) {
            return false;
        }
        BlockPos pos = telephone.getBlockPos();
        TelephoneDirectory.get(level).put(new Entry(TelephoneDirectory.address(level, pos), name, telephone.owner()));
        level.setBlock(pos, telephone.getBlockState().setValue(TelephoneBlock.CONNECTED, true), Block.UPDATE_CLIENTS);
        return true;
    }

    static void open(ServerPlayer player, BlockPos pos) {
        ServerLevel level = player.level();
        GlobalPos source = TelephoneDirectory.address(level, pos);
        var telephone = nearbyTelephone(player, source);
        if (telephone == null) {
            return;
        }
        var directory = TelephoneDirectory.get(level);
        var entry = directory.find(source);
        if (entry == null || !isCurrent(level, entry)) {
            directory.remove(source);
            level.setBlock(pos, telephone.getBlockState().setValue(TelephoneBlock.CONNECTED, false), Block.UPDATE_CLIENTS);
            if (owns(player, telephone.owner())) {
                PacketDistributor.sendToPlayer(player, new TelephonePackets.OpenName(source, ""));
            } else {
                message(player, "unnamed");
            }
        } else if (player.isShiftKeyDown() && owns(player, telephone.owner())) {
            PacketDistributor.sendToPlayer(player, new TelephonePackets.OpenName(source, entry.name()));
        } else if (!canSee(player, entry.owner())) {
            message(player, "denied");
        } else {
            openList(player, directory, entry);
        }
    }

    private static void openList(ServerPlayer player, TelephoneDirectory directory, Entry origin) {
        if (!directory.pendingLists.add(player.getUUID())) {
            return;
        }
        var server = player.level().getServer();
        Map<ScanChunk, CompletableFuture<LevelChunk>> unloaded = new HashMap<>();
        Map<Entry, CompletableFuture<LevelChunk>> candidates = new HashMap<>();
        for (Entry entry : directory.entries()) {
            GlobalPos address = entry.address();
            ServerLevel level = server.getLevel(address.dimension());
            if (level == null || entry == origin) {
                continue;
            }
            ChunkPos pos = ChunkPos.containing(address.pos());
            LevelChunk loaded = level.getChunkSource().getChunkNow(pos.x(), pos.z());
            if (loaded != null && !isCurrent(loaded, entry)) {
                directory.remove(address);
                continue;
            }
            if ((!CROSS_DIMENSION.get() && level != player.level()) || !canSee(player, entry.owner())) {
                continue;
            }
            candidates.put(entry, loaded == null
                    ? unloaded.computeIfAbsent(new ScanChunk(level, pos), ScanChunk::load)
                    : CompletableFuture.completedFuture(loaded));
        }
        CompletableFuture.allOf(unloaded.values().toArray(CompletableFuture<?>[]::new)).thenRunAsync(() -> {
            directory.pendingLists.remove(player.getUUID());
            List<TelephonePackets.Destination> destinations = destinations(player, directory, candidates);
            if (!player.hasDisconnected() && nearbyTelephone(player, origin.address()) != null
                    && directory.find(origin.address()) == origin && canSee(player, origin.owner())) {
                PacketDistributor.sendToPlayer(player, new TelephonePackets.OpenList(origin.address(), destinations,
                        CombatRecord.summary(player).message()));
            }
        }, server);
    }

    private static List<TelephonePackets.Destination> destinations(ServerPlayer player, TelephoneDirectory directory,
                                                                   Map<Entry, CompletableFuture<LevelChunk>> candidates) {
        List<TelephonePackets.Destination> destinations = new ArrayList<>();
        ServerLevel sourceLevel = player.level();
        for (var candidate : candidates.entrySet()) {
            Entry entry = candidate.getKey();
            GlobalPos address = entry.address();
            LevelChunk chunk = candidate.getValue().join();
            if (chunk == null || directory.find(address) != entry) {
                continue;
            }
            if (!isCurrent(chunk, entry)) {
                directory.remove(address);
                continue;
            }
            ServerLevel level = sourceLevel.getServer().getLevel(address.dimension());
            if (level == null || (!CROSS_DIMENSION.get() && level != sourceLevel) || !canSee(player, entry.owner())) {
                continue;
            }
            double scale = DimensionType.getTeleportationScale(level.dimensionType(), sourceLevel.dimensionType());
            Vec3 target = Vec3.atCenterOf(address.pos()).multiply(scale, 1.0, scale);
            long distance = Math.round(Math.sqrt(player.distanceToSqr(target)));
            destinations.add(new TelephonePackets.Destination(address, entry.name(), distance));
        }
        destinations.sort(Comparator.comparingLong(TelephonePackets.Destination::distance)
                .thenComparing(TelephonePackets.Destination::name)
                .thenComparing(destination -> destination.address().dimension().identifier())
                .thenComparing(destination -> destination.address().pos()));
        return destinations;
    }

    private record ScanChunk(ServerLevel level, ChunkPos pos) {
        CompletableFuture<LevelChunk> load() {
            // getChunkFuture waits when invoked on the server thread.
            return CompletableFuture.supplyAsync(
                    () -> level.getChunkSource().getChunkFuture(pos.x(), pos.z(), ChunkStatus.FULL, true), Util.backgroundExecutor())
                    .thenCompose(future -> future)
                    .thenApply(result -> result.orElse(null) instanceof LevelChunk chunk ? chunk : null)
                    .exceptionally(error -> null);
        }
    }

    public static boolean submitName(ServerPlayer player, GlobalPos source, String name) {
        var telephone = nearbyTelephone(player, source);
        if (telephone == null || !owns(player, telephone.owner())) {
            return message(player, "denied");
        }
        if (!connect(player.level(), telephone, name)) {
            return message(player, "invalid_name");
        }
        player.sendOverlayMessage(Component.translatable("telephone.beatjap.named"));
        return true;
    }

    public static boolean travel(ServerPlayer player, GlobalPos source, GlobalPos target) {
        ServerLevel from = player.level();
        var directory = TelephoneDirectory.get(from);
        if (source.equals(target) || nearbyTelephone(player, source) == null) {
            return message(player, "denied");
        }
        var origin = directory.find(source);
        var destination = directory.find(target);
        if (origin == null || !isCurrent(from, origin) || !canSee(player, origin.owner())
                || destination == null || !canSee(player, destination.owner())) {
            return message(player, "denied");
        }
        if (!CROSS_DIMENSION.get() && !source.dimension().equals(target.dimension())) {
            return message(player, "cross_dimension");
        }
        int foodCost = player.isCreative() ? 0 : FOOD_COST.get();
        if (!canTravel(player, foodCost)) {
            return false;
        }
        ServerLevel to = from.getServer().getLevel(target.dimension());
        if (to == null) {
            return message(player, "missing");
        }
        if (!isCurrent(to, destination)) {
            if (directory.find(target) == destination) {
                directory.remove(target);
            }
            return message(player, "missing");
        }
        BlockPos landing = landingAt(to, target.pos());
        if (landing == null) {
            return message(player, "unsafe");
        }
        if (nearbyTelephone(player, source) == null || directory.find(source) != origin || directory.find(target) != destination
                || !canSee(player, origin.owner()) || !canSee(player, destination.owner())) {
            return message(player, "denied");
        }
        if (!canTravel(player, foodCost)) {
            return false;
        }

        from.playSound(null, source.pos(), SoundEvents.NOTE_BLOCK_BELL.value(), SoundSource.BLOCKS, 0.7F, 1.0F);
        var transition = new TeleportTransition(to, Vec3.atBottomCenterOf(landing), Vec3.ZERO,
                player.getYRot(), player.getXRot(), TeleportTransition.PLACE_PORTAL_TICKET);
        if (player.teleport(transition) == null) {
            return message(player, "travel_failed");
        }
        if (foodCost > 0) {
            var food = player.getFoodData();
            food.setFoodLevel(food.getFoodLevel() - foodCost);
            food.setSaturation(Math.min(food.getSaturationLevel(), food.getFoodLevel()));
        }
        player.setData(READY_AT, gameTime(to) + 20L * COOLDOWN.get());
        to.playSound(null, target.pos(), SoundEvents.LEVER_CLICK, SoundSource.BLOCKS, 0.8F, 1.0F);
        return true;
    }

    private static boolean canTravel(ServerPlayer player, int foodCost) {
        long remaining = player.getData(READY_AT) - gameTime(player.level());
        if (remaining > 0) {
            return message(player, "cooldown", (remaining + 19) / 20);
        }
        return player.getFoodData().getFoodLevel() >= foodCost || message(player, "hungry", foodCost);
    }

    private static long gameTime(ServerLevel level) {
        return level.getServer().overworld().getLevelData().getGameTime();
    }

    private static TelephoneBlockEntity nearbyTelephone(ServerPlayer player, GlobalPos source) {
        ServerLevel level = player.level();
        BlockPos pos = source.pos();
        if (!source.dimension().equals(level.dimension()) || !player.isAlive() || player.isSpectator()
                || !level.isInWorldBounds(pos) || !player.mayInteract(level, pos)
                || !player.isWithinBlockInteractionRange(pos, 0)) {
            return null;
        }
        var chunkPos = ChunkPos.containing(pos);
        var chunk = level.getChunkSource().getChunkNow(chunkPos.x(), chunkPos.z());
        return chunk != null && chunk.getBlockEntity(pos) instanceof TelephoneBlockEntity telephone ? telephone : null;
    }

    private static boolean isCurrent(ServerLevel level, Entry entry) {
        return isCurrent(level.getChunkAt(entry.address().pos()), entry);
    }

    private static boolean isCurrent(LevelChunk chunk, Entry entry) {
        BlockPos pos = entry.address().pos();
        var state = chunk.getBlockState(pos);
        return state.getBlock() instanceof TelephoneBlock && state.getValue(TelephoneBlock.CONNECTED)
                && chunk.getBlockEntity(pos) instanceof TelephoneBlockEntity telephone
                && telephone.owner() != null && telephone.owner().id().equals(entry.owner().id());
    }

    private static boolean owns(ServerPlayer player, Owner owner) {
        return owner != null && owner.id().equals(player.getUUID());
    }

    private static boolean canSee(ServerPlayer player, Owner owner) {
        if (VISIBILITY.get() == Visibility.PUBLIC || owns(player, owner)) {
            return true;
        }
        var team = player.getTeam();
        if (team == null) {
            return false;
        }
        var server = player.level().getServer();
        var onlineOwner = server.getPlayerList().getPlayer(owner.id());
        return team == (onlineOwner == null ? server.getScoreboard().getPlayersTeam(owner.name()) : onlineOwner.getTeam());
    }

    private static BlockPos landingAt(ServerLevel level, BlockPos pos) {
        var facing = level.getBlockState(pos).getValue(TelephoneBlock.FACING);
        for (Direction direction : List.of(facing, facing.getClockWise(), facing.getCounterClockWise(), facing.getOpposite())) {
            var candidate = pos.relative(direction);
            if (!hasRoom(level, candidate)) continue;
            var below = candidate.below();
            var floor = level.getBlockState(below);
            if (floor.isCollisionShapeFullBlock(level, below) && floor.getFluidState().isEmpty()
                    && !floor.is(BlockTags.FIRE) && !floor.is(Blocks.MAGMA_BLOCK)) {
                return candidate;
            }
        }
        // The connected station supports the player even though its shape is shorter than a full block.
        var top = pos.above();
        return hasRoom(level, top) ? top : null;
    }

    private static boolean hasRoom(ServerLevel level, BlockPos feet) {
        return level.isInWorldBounds(feet) && level.isInWorldBounds(feet.above())
                && level.getWorldBorder().isWithinBounds(feet)
                && level.getBlockState(feet).isAir() && level.getBlockState(feet.above()).isAir();
    }

    private static boolean message(ServerPlayer player, String key, Object... args) {
        player.sendOverlayMessage(Component.translatable("telephone.beatjap." + key, args));
        return false;
    }
}
