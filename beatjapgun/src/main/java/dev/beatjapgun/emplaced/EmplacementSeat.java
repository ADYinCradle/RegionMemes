package dev.beatjapgun.emplaced;

import net.minecraft.core.BlockPos;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;

public final class EmplacementSeat extends Entity {
    private static final double REAR_OFFSET = .85;
    private EmplacementBlockEntity emplacement;

    EmplacementSeat(EntityType<EmplacementSeat> type, Level level) {
        super(type, level);
        noPhysics = true;
    }

    static @Nullable EmplacementSeat mount(EmplacementBlockEntity emplacement, Player player) {
        var level = player.level();
        var center = Vec3.atBottomCenterOf(emplacement.getBlockPos());
        var facing = emplacement.getBlockState().getValue(HorizontalDirectionalBlock.FACING);
        var feet = center.relative(facing, -REAR_OFFSET);
        var bounds = player.getDimensions(Pose.STANDING).makeBoundingBox(feet);
        if (!EmplacementPart.loaded(level, BlockPos.containing(bounds.minX, bounds.minY, bounds.minZ))
                || !EmplacementPart.loaded(level, BlockPos.containing(bounds.maxX, bounds.maxY, bounds.maxZ))
                || !level.noCollision(player, bounds)) return null;
        var seat = new EmplacementSeat(Emplacements.SEAT.get(), level);
        seat.emplacement = emplacement;
        seat.snapTo(center, facing.toYRot(), 0);
        if (!level.addFreshEntity(seat)) return null;
        // A fresh seat has no other passengers. Allow immediate re-entry after dismounting.
        if (player.startRiding(seat, true, true)) return seat;
        seat.discard();
        return null;
    }

    @Override public Vec3 getPassengerRidingPosition(Entity passenger) {
        return position().relative(getDirection(), -REAR_OFFSET).add(passenger.getVehicleAttachmentPoint(this));
    }

    @Override public Vec3 getDismountLocationForPassenger(LivingEntity passenger) {
        return passenger.position();
    }

    static boolean active(Player player) {
        return player.isAlive() && !player.isSpectator()
                && !(player instanceof ServerPlayer serverPlayer && serverPlayer.hasDisconnected());
    }

    private boolean valid(Player player) {
        return active(player) && !emplacement.isRemoved() && emplacement.intact();
    }

    public static void control(Player player, Emplacements.Control input) {
        if (!(player.getVehicle() instanceof EmplacementSeat seat) || seat.getId() != input.seatId()
                || seat.emplacement.operator() != player || !seat.valid(player) || player.isShiftKeyDown()
                || player.containerMenu != player.inventoryMenu) return;
        if (input.reload()) seat.emplacement.reload(player, null);
        else seat.emplacement.fire((ServerLevel) player.level(), player);
    }

    @Override public void tick() {
        if (level().isClientSide()) return;
        if (!(getFirstPassenger() instanceof Player player) || !valid(player)) discard();
        else emplacement.tickReload(player);
    }

    @Override protected void removePassenger(Entity passenger) {
        super.removePassenger(passenger);
        // Let tick discard the empty seat after ServerPlayer sends its final passenger list.
        if (!level().isClientSide()) emplacement.release();
    }

    // EntityType.noSave() prevents server-side riding. Suppress chunk and RootVehicle saves here.
    @Override public boolean shouldBeSaved() { return false; }
    @Override public boolean saveAsPassenger(ValueOutput output) { return false; }
    @Override public boolean hurtServer(ServerLevel level, DamageSource source, float damage) { return false; }
    @Override protected void defineSynchedData(SynchedEntityData.Builder builder) {}
    @Override protected void readAdditionalSaveData(ValueInput input) {}
    @Override protected void addAdditionalSaveData(ValueOutput output) {}
}
