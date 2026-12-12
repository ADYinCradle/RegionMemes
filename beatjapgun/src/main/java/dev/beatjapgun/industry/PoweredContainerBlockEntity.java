package dev.beatjapgun.industry;

import dev.beatjapgun.power.PoweredMachineBlockEntity;
import dev.beatjapgun.power.io.MachineIO;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.NonNullList;
import net.minecraft.core.component.DataComponentGetter;
import net.minecraft.core.component.DataComponentMap;
import net.minecraft.core.component.DataComponents;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.world.Container;
import net.minecraft.world.ContainerHelper;
import net.minecraft.world.LockCode;
import net.minecraft.world.MenuProvider;
import net.minecraft.world.Nameable;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.ItemContainerContents;
import net.minecraft.world.level.block.entity.BaseContainerBlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;

public abstract class PoweredContainerBlockEntity extends PoweredMachineBlockEntity
        implements MachineIO, MenuProvider, Nameable {
    protected final NonNullList<ItemStack> items;
    private LockCode lock = LockCode.NO_LOCK;
    private @Nullable Component name;

    protected PoweredContainerBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state,
            int slots, int capacity, int maxInput) {
        super(type, pos, state, EnergyRole.CONSUMER, capacity, maxInput, 0);
        items = NonNullList.withSize(slots, ItemStack.EMPTY);
    }

    @Override public int getContainerSize() { return items.size(); }
    @Override public boolean isEmpty() { return items.stream().allMatch(ItemStack::isEmpty); }
    @Override public ItemStack getItem(int slot) { return items.get(slot); }
    @Override public void clearContent() { items.clear(); }
    @Override public ItemStack removeItemNoUpdate(int slot) { return ContainerHelper.takeItem(items, slot); }
    @Override public boolean stillValid(Player player) { return Container.stillValidBlockEntity(this, player); }

    @Override public ItemStack removeItem(int slot, int count) {
        var removed = ContainerHelper.removeItem(items, slot, count);
        if (!removed.isEmpty()) setChanged();
        return removed;
    }

    @Override public void setItem(int slot, ItemStack stack) {
        items.set(slot, stack);
        stack.limitSize(getMaxStackSize(stack));
        setChanged();
    }

    @Override public Component getName() { return name != null ? name : getBlockState().getBlock().getName(); }
    @Override public Component getDisplayName() { return getName(); }
    @Override public @Nullable Component getCustomName() { return name; }
    @Override public boolean canOpen(Player player) { return lock.canUnlock(player); }
    public boolean isLocked() { return !lock.equals(LockCode.NO_LOCK); }

    @Override public @Nullable AbstractContainerMenu createMenu(int id, Inventory inventory, Player player) {
        if (canOpen(player)) return createMenu(id, inventory);
        BaseContainerBlockEntity.sendChestLockedNotifications(Vec3.atCenterOf(worldPosition), player, getDisplayName());
        return null;
    }

    protected abstract AbstractContainerMenu createMenu(int id, Inventory inventory);

    @Override public ClientboundBlockEntityDataPacket getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }

    @Override public CompoundTag getUpdateTag(HolderLookup.Provider registries) { return itemFaces().updateTag(); }

    @Override protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        itemFaces().load(input);
        lock = LockCode.fromTag(input);
        name = parseCustomNameSafe(input, "CustomName");
        items.clear();
        ContainerHelper.loadAllItems(input, items);
    }

    @Override protected void saveAdditional(ValueOutput output) {
        super.saveAdditional(output);
        itemFaces().save(output);
        lock.addToTag(output);
        output.storeNullable("CustomName", ComponentSerialization.CODEC, name);
        ContainerHelper.saveAllItems(output, items);
    }

    @Override protected void applyImplicitComponents(DataComponentGetter components) {
        super.applyImplicitComponents(components);
        name = components.get(DataComponents.CUSTOM_NAME);
        lock = components.getOrDefault(DataComponents.LOCK, LockCode.NO_LOCK);
        components.getOrDefault(DataComponents.CONTAINER, ItemContainerContents.EMPTY).copyInto(items);
    }

    @Override protected void collectImplicitComponents(DataComponentMap.Builder components) {
        super.collectImplicitComponents(components);
        components.set(DataComponents.CUSTOM_NAME, name);
        if (isLocked()) components.set(DataComponents.LOCK, lock);
        components.set(DataComponents.CONTAINER, ItemContainerContents.fromItems(items));
    }

    @Override public void removeComponentsFromTag(ValueOutput output) {
        super.removeComponentsFromTag(output);
        output.discard("CustomName");
        output.discard("lock");
        output.discard("Items");
    }
}
