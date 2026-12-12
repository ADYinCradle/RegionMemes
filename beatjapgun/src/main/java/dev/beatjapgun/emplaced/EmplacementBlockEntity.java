package dev.beatjapgun.emplaced;

import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.component.DataComponentMap;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.util.Prediction;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import org.jspecify.annotations.Nullable;

public final class EmplacementBlockEntity extends BlockEntity {
    public static final int DEPLOY_TICKS = 30, PACK_TICKS = 20;
    private ItemStack equipment;
    private long readyAt;
    private @Nullable EmplacementSeat seat;
    private boolean clientOccupied;
    private @Nullable UUID packingPlayer;
    private long packStart, lastUse;

    public EmplacementBlockEntity(BlockPos pos, BlockState state) {
        super(Emplacements.TYPE.get(), pos, state);
        equipment = new ItemStack(state.getBlock());
    }

    public void deploy(ItemStack stack) {
        // Keep the complete item patch, including removals, in one place.
        setComponents(DataComponentMap.EMPTY);
        equipment = stack.copyWithCount(1);
        readyAt = level.getGameTime() + DEPLOY_TICKS;
        setChanged();
        sync();
    }

    public ItemStack equipment() { return equipment.copy(); }
    public int rounds() { return equipment.getOrDefault(Emplacements.ROUNDS.get(), 0); }
    public boolean ready() { return level.getGameTime() >= readyAt; }
    public boolean occupied() { return level.isClientSide() ? clientOccupied : seat != null; }
    public @Nullable Player operator() { return seat == null ? null : (Player) seat.getFirstPassenger(); }

    public void interact(Player player) {
        if (!ready() || occupied() || !player.isAlive() || player.isSpectator()
                || !player.isWithinBlockInteractionRange(worldPosition, 0)) return;
        if (player.isShiftKeyDown()) {
            if (player.mayBuild() && level.mayInteract(player, worldPosition)) pack(player);
            return;
        }
        packingPlayer = null;
        seat = EmplacementSeat.mount(this, player);
        if (seat == null) player.sendOverlayMessage(Component.translatable("emplaced.beatjapgun.no_room"));
        else sync();
    }

    private void pack(Player player) {
        long now = level.getGameTime();
        // Holding use repeats the vanilla block interaction every four ticks.
        if (!player.getUUID().equals(packingPlayer) || now - lastUse > 8) {
            packingPlayer = player.getUUID();
            packStart = now;
        }
        lastUse = now;
        if (now - packStart >= PACK_TICKS && level.removeBlock(worldPosition, false))
            player.getInventory().placeItemBackInInventory(equipment(), Prediction.SERVER_ONLY);
    }

    void release() {
        seat = null;
        if (!isRemoved()) sync();
    }

    @Override public void setRemoved() {
        super.setRemoved();
        packingPlayer = null;
        if (seat != null) seat.discard();
    }

    @Override protected void saveAdditional(ValueOutput output) {
        super.saveAdditional(output);
        output.store("equipment", ItemStack.CODEC, equipment);
        output.putLong("ready_at", readyAt);
    }

    @Override protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        readyAt = input.getLongOr("ready_at", 0);
        clientOccupied = input.getBooleanOr("occupied", false);
        equipment = input.read("equipment", ItemStack.CODEC)
                .filter(item -> item.is(getBlockState().getBlock().asItem()) && item.getCount() == 1)
                .orElseGet(() -> new ItemStack(getBlockState().getBlock()));
    }

    private void sync() {
        level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), Block.UPDATE_CLIENTS);
    }

    @Override public ClientboundBlockEntityDataPacket getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }

    @Override public CompoundTag getUpdateTag(HolderLookup.Provider registries) {
        var tag = saveWithoutMetadata(registries);
        tag.putBoolean("occupied", occupied());
        return tag;
    }
}
