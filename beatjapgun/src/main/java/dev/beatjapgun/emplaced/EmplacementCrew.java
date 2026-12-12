package dev.beatjapgun.emplaced;

import com.mojang.datafixers.util.Pair;
import dev.beatjapgun.BeatjapGun;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.phys.Vec2;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.capabilities.EntityCapability;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.EntityLeaveLevelEvent;
import net.neoforged.neoforge.event.tick.LevelTickEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;
import org.jspecify.annotations.Nullable;

/** Server-only assignment. A walking recruit has a destination but no right to occupy the station yet. */
public final class EmplacementCrew {
    public enum Role { OPERATOR, ASSISTANT }
    public static final int LOOK_TICKS = 20;

    private static final int SELECT_TICKS = 200, WALK_TICKS = 200, ORDER_RANGE = 8;
    static final EntityCapability<UUID, Void> OWNER =
            EntityCapability.createVoid(Identifier.parse("beatjap:soldier_owner"), UUID.class);
    private static final EntityCapability<Runnable, BlockPos> POST =
            EntityCapability.create(Identifier.parse("beatjap:crew_post"), Runnable.class, BlockPos.class);
    private static final DeferredRegister<AttachmentType<?>> DATA =
            DeferredRegister.create(NeoForgeRegistries.Keys.ATTACHMENT_TYPES, BeatjapGun.MOD_ID);
    private record Selection(int id, long until) {}
    private static final DeferredHolder<AttachmentType<?>, AttachmentType<Selection>> SELECTED =
            DATA.register("selected_guard", () -> AttachmentType.builder(() -> new Selection(-1, 0))
                    .sync((holder, player) -> holder == player, StreamCodec.composite(
                            ByteBufCodecs.VAR_INT, Selection::id, ByteBufCodecs.VAR_LONG, Selection::until, Selection::new)).build());
    private static final DeferredHolder<AttachmentType<?>, AttachmentType<Map<Mob, EmplacementCrew>>> ORDERS =
            DATA.register("crew_orders", () -> AttachmentType.<Map<Mob, EmplacementCrew>>builder(() -> new HashMap<>()).build());
    private static final DeferredHolder<AttachmentType<?>, AttachmentType<Pair<Boolean, BlockPos>>> DUTY =
            DATA.register("crew_pose", () -> AttachmentType.builder(() -> Pair.of(false, BlockPos.ZERO))
                    .sync(StreamCodec.composite(ByteBufCodecs.BOOL, Pair::getFirst,
                            BlockPos.STREAM_CODEC, Pair::getSecond, Pair::of)).build());
    private static final DeferredHolder<AttachmentType<?>, AttachmentType<Pair<Item, Long>>> SUPPLY =
            DATA.register("crew_supply_pose", () -> AttachmentType.builder(() -> Pair.of(Items.AIR, 0L))
                    .sync(StreamCodec.composite(ByteBufCodecs.registry(Registries.ITEM), Pair::getFirst,
                            ByteBufCodecs.VAR_LONG, Pair::getSecond, Pair::of)).build());

    private final EmplacementBlockEntity station;
    private final Mob soldier;
    private final Player owner;
    private final Role role;
    private final BlockPos post;
    private final long deadline;
    private boolean onDuty;
    @Nullable Vec2 displayLook;

    private EmplacementCrew(EmplacementBlockEntity station, Mob soldier, Player owner, Role role, BlockPos post) {
        this.station = station;
        this.soldier = soldier;
        this.owner = owner;
        this.role = role;
        this.post = post;
        deadline = owner.level().getGameTime() + WALK_TICKS;
    }

    public Role role() { return role; }
    public BlockPos anchor() { return station.getBlockPos(); }
    public BlockPos post() { return post; }
    Player owner() { return owner; }
    public UUID ownerId() { return owner.getUUID(); }
    public Mob soldier() { return soldier; }
    public boolean onDuty() { return onDuty; }

    static void register(IEventBus bus) {
        DATA.register(bus);
        bus.addListener(EmplacementCrew::capabilities);
        NeoForge.EVENT_BUS.addListener(EmplacementCrew::tick);
        NeoForge.EVENT_BUS.addListener(EmplacementCrew::leave);
    }

    private static void capabilities(RegisterCapabilitiesEvent event) {
        var select = EntityCapability.create(Identifier.parse("beatjapgun:select_guard"), Runnable.class, Mob.class);
        var recall = EntityCapability.create(Identifier.parse("beatjapgun:recall_guard"), Runnable.class, Mob.class);
        event.registerEntity(select, EntityTypes.PLAYER, (player, mob) -> () -> {
            player.setData(SELECTED, new Selection(mob.getId(), player.level().getGameTime() + SELECT_TICKS));
            message(player, "selected");
        });
        event.registerEntity(recall, EntityTypes.PLAYER, (player, mob) -> () -> {
            var selected = player.getExistingDataOrNull(SELECTED);
            if (selected != null && selected.id == mob.getId()) {
                player.removeData(SELECTED);
                if (player.level().getGameTime() < selected.until) message(player, "cancelled");
            }
            var order = of(mob);
            if (order != null && order.owner == player) order.release();
        });
    }

    public static @Nullable EmplacementCrew of(Mob soldier) {
        var orders = soldier.level().getExistingDataOrNull(ORDERS);
        return orders == null ? null : orders.get(soldier);
    }

    public static boolean selecting(Player player) {
        var selected = player.getExistingDataOrNull(SELECTED);
        return selected != null && player.level().getGameTime() < selected.until && !player.isShiftKeyDown()
                && player.getMainHandItem().isEmpty() && player.getOffhandItem().isEmpty();
    }

    private static void message(Player player, String key) {
        player.sendOverlayMessage(Component.translatable("emplaced.beatjapgun.crew." + key));
    }

    private static boolean available(Mob mob, Player player) {
        return mob.isAlive() && !mob.isPassenger() && !mob.isLeashed() && !mob.isNoAi()
                && player.getUUID().equals(mob.getCapability(OWNER));
    }

    private static boolean friendly(EmplacementBlockEntity station, Player owner) {
        var operator = station.crew(Role.OPERATOR);
        var leader = operator == null ? station.operator() : operator.owner;
        return leader != null && (leader == owner || leader.isAlliedTo(owner) || !((ServerLevel) owner.level()).isPvpAllowed());
    }

    static void assign(EmplacementBlockEntity station, Player player) {
        var level = player.level();
        var anchor = station.getBlockPos();
        var selected = player.getData(SELECTED);
        if (!(level.getEntity(selected.id) instanceof Mob mob) || !available(mob, player)
                || !player.closerThan(mob, ORDER_RANGE) || !anchor.closerToCenterThan(mob.position(), ORDER_RANGE)
                || player.containerMenu != player.inventoryMenu || !EmplacementPart.mayRemove(level, anchor, station.kind, player)) {
            message(player, "unavailable");
            return;
        }
        var role = station.occupied() ? Role.ASSISTANT : Role.OPERATOR;
        if (station.crew(role) != null || role == Role.ASSISTANT && !friendly(station, player)) {
            message(player, "busy");
            return;
        }
        var facing = station.getBlockState().getValue(HorizontalDirectionalBlock.FACING);
        var rear = anchor.relative(facing.getOpposite());
        var posts = role == Role.OPERATOR ? List.of(rear)
                : List.of(rear.relative(facing.getClockWise()), rear.relative(facing.getCounterClockWise()));
        var post = posts.stream().filter(pos -> standable(mob, pos))
                .min(Comparator.comparingDouble(pos -> pos.distToCenterSqr(mob.position()))).orElse(null);
        if (post == null) {
            message(player, "blocked");
            return;
        }
        var action = mob.getCapability(POST, post);
        if (action == null) {
            message(player, "unavailable");
            return;
        }
        var order = new EmplacementCrew(station, mob, player, role, post);
        player.removeData(SELECTED);
        level.getData(ORDERS).put(mob, order);
        station.reserve(order);
        action.run();
        message(player, role == Role.OPERATOR ? "going" : "helping");
    }

    private static boolean standable(Mob mob, BlockPos pos) {
        var level = mob.level();
        return EmplacementPart.loaded(level, pos) && level.getWorldBorder().isWithinBounds(pos)
                && EmplacementPart.supported(level, pos) && level.getFluidState(pos).isEmpty()
                && level.noBlockCollision(mob, mob.getDimensions(mob.getPose()).makeBoundingBox(Vec3.atBottomCenterOf(pos)));
    }

    private static void tick(LevelTickEvent.Post event) {
        if (!(event.getLevel() instanceof ServerLevel level)) return;
        var orders = level.getExistingDataOrNull(ORDERS);
        if (orders == null || orders.isEmpty()) return;
        // Releases and hits may remove other orders during this tick.
        var current = List.copyOf(orders.values());
        for (var order : current)
            if (orders.containsKey(order.soldier)) order.update(level);
        // Validate both posts before advancing one transfer per station.
        for (var order : current)
            if (order.onDuty() && (order.role == Role.ASSISTANT || !order.station.assisted()))
                order.tickSupply(level);
        for (var order : current)
            if (order.onDuty && order.role == Role.OPERATOR && order.soldier.isAlive()
                    && level.isPositionEntityTicking(order.post) && order.station.canFire())
                EmplacementActor.act(level, order, order.station);
    }

    private void tickSupply(ServerLevel level) {
        // An arriving assistant does not take over a transfer already started by the operator.
        var before = station.supplyingSoldier();
        station.tickSupply(this);
        var after = station.supplyingSoldier();
        if (before == after) return;
        if (before != null) before.removeData(SUPPLY);
        if (after != null) after.setData(SUPPLY, Pair.of(station.kind.ammo(), level.getGameTime()));
    }

    private void update(ServerLevel level) {
        boolean arrived = soldier.onGround() && post.equals(soldier.blockPosition());
        if (!EmplacementSeat.active(owner) || owner.level() != level || !available(soldier, owner)
                || !station.intact() || !standable(soldier, post) || role == Role.ASSISTANT && !friendly(station, owner)
                || (onDuty ? !arrived : level.getGameTime() >= deadline)) {
            release();
        } else if (!onDuty && arrived) {
            onDuty = true;
            soldier.setData(DUTY, Pair.of(role == Role.OPERATOR, anchor()));
            station.sync();
            message(owner, role == Role.OPERATOR ? "arrived" : "waiting");
        }
    }

    private static void leave(EntityLeaveLevelEvent event) {
        if (!(event.getLevel() instanceof ServerLevel)) return;
        if (event.getEntity() instanceof Player player) {
            player.removeData(SELECTED);
            return;
        }
        if (event.getEntity() instanceof Mob mob) {
            var order = of(mob);
            if (order != null) order.release();
        }
    }

    static void logout(Player player) {
        var orders = player.level().getExistingDataOrNull(ORDERS);
        if (orders != null)
            for (var order : List.copyOf(orders.values())) if (order.owner == player) order.release();
    }

    public void release() {
        if (!station.getLevel().getData(ORDERS).remove(soldier, this)) return;
        if (soldier.hasData(SUPPLY)) soldier.removeData(SUPPLY);
        if (onDuty) soldier.removeData(DUTY);
        onDuty = false;
        var follow = soldier.getCapability(POST, null);
        if (follow != null) follow.run();
        station.releaseCrew(role);
        if (soldier.isAlive() && EmplacementSeat.active(owner)) message(owner, "recalled");
    }
}
