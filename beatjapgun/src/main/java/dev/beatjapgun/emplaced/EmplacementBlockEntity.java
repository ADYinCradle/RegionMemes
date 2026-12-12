package dev.beatjapgun.emplaced;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.GunLoadout;
import dev.beatjapgun.compat.SkillLink;
import java.util.Optional;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.component.DataComponentMap;
import net.minecraft.core.component.DataComponents;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Prediction;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.Container;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.ItemContainerContents;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.Vec2;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.network.PacketDistributor;
import net.neoforged.neoforge.registries.NeoForgeRegistries;
import org.jspecify.annotations.Nullable;

public final class EmplacementBlockEntity extends BlockEntity {
    private static final Identifier FACTION = Identifier.parse("beatjap:player_faction");
    public static final Identifier BALU_MODEL = Armory.id("type92_infantry_gun_balu");
    public final EmplacementConfig.Kind kind;
    private ItemStack equipment;
    private long readyAt;
    private @Nullable EmplacementSeat seat;
    private @Nullable EmplacementCrew guard, assistant;
    private boolean clientAssistant;
    private int clientOperator = -1, clientGuard = -1;
    private @Nullable Vec2 clientGuardLook;
    private long nextShot, lastShot = -100, reloadEnd;
    private @Nullable Player loader;
    private @Nullable InteractionHand supplyHand;
    private @Nullable CrewSupply supply;
    private long nextSupplyCheck;
    private @Nullable UUID packingPlayer;
    private long packStart, lastUse;

    public EmplacementBlockEntity(BlockPos pos, BlockState state) {
        super(Emplacements.TYPE.get(), pos, state);
        kind = EmplacementConfig.Kind.of(state);
        equipment = new ItemStack(state.getBlock());
    }

    public void deploy(ItemStack stack) {
        // Keep the complete item patch, including removals, in one place.
        setComponents(DataComponentMap.EMPTY);
        equipment = stack.copyWithCount(1);
        readyAt = level.getGameTime() + kind.deployTicks();
        setChanged();
        sync();
    }

    public ItemStack equipment() { return equipment.copy(); }
    public @Nullable Identifier itemModel() { return equipment.get(DataComponents.ITEM_MODEL); }
    public int rounds() { return equipment.getOrDefault(Emplacements.ROUNDS.get(), 0); }
    public boolean ready() { return level.getGameTime() >= readyAt; }
    public boolean occupied() { return (level.isClientSide() ? clientOperator != -1 : seat != null) || guarded(); }
    public boolean guarded() { return level.isClientSide() ? clientGuard != -1 : guard != null && guard.onDuty(); }
    public int clientGuardId() { return clientGuard; }
    public @Nullable Vec2 clientGuardLook() { return clientGuardLook; }
    public boolean assisted() { return level.isClientSide() ? clientAssistant : assistant != null && assistant.onDuty(); }

    /** Server orders include recruits still walking. Check onDuty() before using a role. */
    public @Nullable EmplacementCrew crew(EmplacementCrew.Role role) {
        return role == EmplacementCrew.Role.OPERATOR ? guard : assistant;
    }

    void reserve(EmplacementCrew order) {
        if (order.role() == EmplacementCrew.Role.OPERATOR) guard = order;
        else assistant = order;
    }

    void releaseCrew(EmplacementCrew order) {
        if (order.owner() == null || supply != null && supply.crew() == order) cancelReload();
        if (order.role() == EmplacementCrew.Role.OPERATOR) {
            guard = null;
            if (assistant != null) {
                assistant.release();
                return;
            }
        } else assistant = null;
        if (!isRemoved()) sync();
    }

    public boolean canRemove(Player player) {
        return !BattleStock.of(this).occupied() && !occupied() && intact()
                && EmplacementPart.mayRemove(level, worldPosition, kind, player);
    }
    boolean intact() {
        return EmplacementPart.layout(level, worldPosition, kind) == EmplacementPart.Layout.INTACT;
    }
    public @Nullable Player operator() {
        if (level.isClientSide()) return level.getEntity(clientOperator) instanceof Player player ? player : null;
        return seat == null ? null : (Player) seat.getFirstPassenger();
    }

    public boolean reloading() { return reloadEnd > 0; }
    /** Server only. The recruit currently fetching supplies, if any. */
    public @Nullable Mob supplyingSoldier() { return supply == null ? null : supply.crew().soldier(); }
    public boolean cycling() { return level.getGameTime() < nextShot; }
    public long lastShot() { return lastShot; }

    private boolean canSupply(Player helper, InteractionHand hand, Player rider) {
        return EmplacementSeat.active(helper) && !helper.isPassenger() && helper.level() == level
                && helper.isWithinBlockInteractionRange(worldPosition, 0) && helper.getItemInHand(hand).is(kind.ammo())
                && (helper.getTeam() == null && rider.getTeam() == null || rider.isAlliedTo(helper));
    }

    public void assist(Player helper, InteractionHand hand) {
        var rider = operator();
        if (rider != null && canSupply(helper, hand, rider)) reload(helper, hand);
    }

    void reload(Player player, @Nullable InteractionHand hand) {
        if (reloading() || rounds() >= kind.capacity()) return;
        if (hand == null && player.getInventory().countItem(kind.ammo()) == 0) {
            player.sendOverlayMessage(Component.translatable("armory.beatjapgun.no_reserve", kind.ammo().getDefaultInstance().getHoverName()));
            return;
        }
        loader = player;
        supplyHand = hand;
        if (hand != null) player.sendOverlayMessage(Component.translatable("emplaced.beatjapgun.supplying"));
        startReload();
    }

    private void startReload() {
        int ticks = kind.machineGun() ? GunLoadout.EMPTY.reloadTicks(kind.reload(), equipment, kind.ammo(), loader) : kind.reload();
        reloadEnd = level.getGameTime() + ticks;
        level.playSound(null, worldPosition, SoundEvents.IRON_TRAPDOOR_OPEN, SoundSource.BLOCKS, .45F, 1.6F);
        sync();
    }

    void tickBattleSupply() {
        if (!ready() || rounds() != 0) return;
        var stock = BattleStock.of(this);
        if (!reloading()) {
            if (stock.reserve().size() > 0) startReload();
            return;
        }
        if (level.getGameTime() < reloadEnd) return;
        // Only the completed transfer changes the two parts of the anchor's inventory.
        var source = new SimpleContainer(stock.reserve().itemCopies().toArray(ItemStack[]::new));
        int added = take(source, kind.capacity());
        if (added > 0) {
            var reserve = ItemContainerContents.fromItems(source.removeAllItems());
            setData(BattleStock.TYPE, new BattleStock(stock.claim(), reserve));
        }
        finishReload(added);
    }

    void tickSupply(EmplacementCrew supplier) {
        long now = level.getGameTime();
        if (supply == null) {
            if (reloading() || now < nextSupplyCheck || rounds() != 0) return;
            supply = CrewSupply.find(level, supplier, kind);
            if (supply == null) nextSupplyCheck = now + CrewSupply.RETRY_TICKS;
            else startReload();
            return;
        }
        int room = kind.capacity() - rounds();
        int added = 0;
        if (room > 0 && supply.present(level)) {
            if (now < reloadEnd) return;
            var stock = supply.stock(level);
            if (stock == supply.crate()) added = take(stock, room);
        }
        if (added == 0) nextSupplyCheck = now + CrewSupply.RETRY_TICKS;
        finishReload(added);
    }

    void tickReload(Player rider) {
        if (loader == null) return;
        if (loader.containerMenu != loader.inventoryMenu || rider.isShiftKeyDown()
                || supplyHand != null && !canSupply(loader, supplyHand, rider)) {
            cancelReload();
            sync();
            return;
        }
        if (level.getGameTime() < reloadEnd) return;
        int room = Math.max(0, kind.capacity() - rounds());
        int added;
        var inventory = loader.getInventory();
        if (supplyHand != null) {
            var stack = loader.getItemInHand(supplyHand);
            added = Math.min(room, stack.getCount());
            stack.shrink(added);
            loader.sendOverlayMessage(Component.translatable("emplaced.beatjapgun.supplied", added));
        } else added = take(inventory, room);
        if (added > 0) inventory.setChanged();
        finishReload(added);
    }

    private int take(Container source, int room) {
        int added = 0;
        var ammo = kind.ammo();
        for (int slot = 0; slot < source.getContainerSize() && added < room; slot++)
            if (source.getItem(slot).is(ammo)) added += source.removeItem(slot, room - added).getCount();
        return added;
    }

    private void finishReload(int added) {
        if (added > 0) {
            equipment.set(Emplacements.ROUNDS.get(), rounds() + added);
            setChanged();
            level.playSound(null, worldPosition, SoundEvents.IRON_TRAPDOOR_CLOSE, SoundSource.BLOCKS, .45F, 1.6F);
        }
        cancelReload();
        sync();
    }

    private void cancelReload() {
        loader = null;
        supplyHand = null;
        supply = null;
        reloadEnd = 0;
    }

    boolean canFire() { return ready() && rounds() > 0 && !cycling(); }

    void fire(ServerLevel server, Player player) {
        if (loader == player || !canFire()) return;
        fire(server, new EmplacementActor(player, player), null, 1);
    }

    // Called after the station and duty checks, with a visible target or the player's view.
    void fire(ServerLevel server, EmplacementActor actor, @Nullable LivingEntity target, int intervalMultiplier) {
        var operator = actor.operator();
        Vec3 look = target == null ? operator.getLookAngle()
                : (kind.indirect() ? target.position() : target.getBoundingBox().getCenter()).subtract(operator.getEyePosition()).normalize();
        var aim = EmplacementAim.trace(operator, this, look);
        if (target != null && !kind.indirect()
                && (!(aim.hit() instanceof EntityHitResult hit) || hit.getEntity() != target)) return;
        if (aim.valid() && kind.machineGun()) {
            double scale = operator instanceof Player player ? SkillLink.spreadMultiplier(player) : 1;
            aim = aim.spread(operator, this, look, EmplacementConfig.SPREAD.get() * scale);
        }
        if (!aim.valid()) {
            if (operator instanceof Player player) player.sendOverlayMessage(aim.message());
            return;
        }
        if (target != null && !actor.clear(server, aim, kind.radius())) return;
        equipment.set(Emplacements.ROUNDS.get(), rounds() - 1);
        lastShot = level.getGameTime();
        var rotation = target == null ? operator.getRotationVector() : look.rotation();
        if (guard != null) guard.displayLook = rotation;
        nextShot = lastShot + kind.interval() * intervalMultiplier;
        setChanged();
        sync();
        aim.resolve(server, actor, this, equipment, rotation);
        if (kind.machineGun() && operator instanceof ServerPlayer shooter) {
            double scale = SkillLink.recoilMultiplier(shooter);
            PacketDistributor.sendToPlayer(shooter, new Armory.ShotRecoil(
                    (float) (EmplacementConfig.RECOIL_PITCH.get() * scale),
                    (float) (EmplacementConfig.RECOIL_YAW.get() * scale)));
        }
    }

    public void interact(Player player) {
        if (!ready() || BattleStock.of(this).occupied() || !EmplacementSeat.active(player) || player.level() != level || player.isPassenger()
                || !player.isWithinBlockInteractionRange(worldPosition, 0) || !intact()) return;
        if (EmplacementCrew.selecting(player)) {
            EmplacementCrew.assign(this, player);
            if (guard != null) BattleStock.capture(this);
            return;
        }
        if (occupied()) return;
        if (player.isShiftKeyDown()) {
            if (player.mayBuild() && EmplacementPart.mayRemove(level, worldPosition, kind, player)) pack(player);
            return;
        }
        packingPlayer = null;
        seat = EmplacementSeat.mount(this, player);
        if (seat == null) player.sendOverlayMessage(Component.translatable("emplaced.beatjapgun.no_room"));
        else if (guard != null) guard.release();
        else sync();
        if (seat != null) BattleStock.capture(this);
    }

    private void pack(Player player) {
        long now = level.getGameTime();
        // Holding use repeats the vanilla block interaction every four ticks.
        if (!player.getUUID().equals(packingPlayer) || now - lastUse > 8) {
            packingPlayer = player.getUUID();
            packStart = now;
        }
        lastUse = now;
        if (now - packStart < EmplacementConfig.PACK.get()) return;
        var reserve = BattleStock.removeForPacking(this);
        if (reserve == null) return;
        var packed = equipment();
        if (kind == EmplacementConfig.Kind.TYPE92_INFANTRY_GUN && capturedByBalu(player))
            packed.set(DataComponents.ITEM_MODEL, BALU_MODEL);
        player.getInventory().placeItemBackInInventory(packed, Prediction.SERVER_ONLY);
        reserve.itemCopies().forEach(stack -> player.getInventory().placeItemBackInInventory(stack, Prediction.SERVER_ONLY));
    }

    private static boolean capturedByBalu(Player player) {
        var type = NeoForgeRegistries.ATTACHMENT_TYPES.getValue(FACTION);
        return type != null && player.getExistingDataOrNull(type) instanceof Optional<?> faction
                && faction.orElse(null) instanceof StringRepresentable side && side.getSerializedName().equals("gong");
    }

    @Override public void onLoad() {
        super.onLoad();
        if (kind.size() > 1 && level instanceof ServerLevel server)
            server.scheduleTick(worldPosition, getBlockState().getBlock(), 1);
    }

    @Override public void preRemoveSideEffects(BlockPos pos, BlockState state) {
        if (level instanceof ServerLevel server) {
            BattleStock.drop(server, this);
            EmplacementPart.clear(server, pos, kind);
        }
        super.preRemoveSideEffects(pos, state);
    }

    void release() {
        seat = null;
        cancelReload();
        if (assistant != null) assistant.release();
        else if (!isRemoved()) sync();
    }

    @Override public void setRemoved() {
        super.setRemoved();
        packingPlayer = null;
        if (guard != null) guard.release();
        if (seat != null) seat.discard();
    }

    @Override protected void saveAdditional(ValueOutput output) {
        super.saveAdditional(output);
        output.store("equipment", ItemStack.CODEC, equipment);
        output.putLong("ready_at", readyAt);
        output.putLong("next_shot", nextShot);
    }

    @Override protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        readyAt = input.getLongOr("ready_at", 0);
        nextShot = input.getLongOr("next_shot", 0);
        clientOperator = input.getIntOr("operator", -1);
        clientGuard = input.getIntOr("guard_id", -1);
        clientGuardLook = input.read("guard_look", Vec2.CODEC).orElse(null);
        clientAssistant = input.getBooleanOr("assistant", false);
        lastShot = input.getLongOr("last_shot", -100);
        reloadEnd = input.getLongOr("reload_end", 0);
        equipment = input.read("equipment", ItemStack.CODEC)
                .filter(item -> item.is(getBlockState().getBlock().asItem()) && item.getCount() == 1)
                .orElseGet(() -> new ItemStack(getBlockState().getBlock()));
    }

    void sync() {
        level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), Block.UPDATE_CLIENTS);
    }

    @Override public ClientboundBlockEntityDataPacket getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }

    @Override public CompoundTag getUpdateTag(HolderLookup.Provider registries) {
        var tag = saveWithoutMetadata(registries);
        var player = operator();
        if (player != null) tag.putInt("operator", player.getId());
        if (guarded()) {
            tag.putInt("guard_id", guard.soldier().getId());
            if (level.getGameTime() - lastShot < EmplacementCrew.LOOK_TICKS)
                tag.storeNullable("guard_look", Vec2.CODEC, guard.displayLook);
        }
        if (assisted()) tag.putBoolean("assistant", true);
        tag.putLong("last_shot", lastShot);
        tag.putLong("reload_end", reloadEnd);
        return tag;
    }
}
