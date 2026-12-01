package dev.beatjapgun.industry;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.NonNullList;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.ItemTags;
import net.minecraft.util.Mth;
import net.minecraft.world.ContainerHelper;
import net.minecraft.world.Containers;
import net.minecraft.world.WorldlyContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.CookingFuel;
import net.minecraft.world.item.crafting.RecipeManager;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BaseContainerBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.level.storage.loot.providers.number.ints.ResolvableInt;
import org.jspecify.annotations.Nullable;

public final class LatheBlockEntity extends BaseContainerBlockEntity implements WorldlyContainer {
    public static final int INPUT = 0, FUEL = 1, OUTPUT = 2, BLUEPRINT = 3, TEMPLATE = 4, COPY_BASE = 5;
    static final int SLOT_COUNT = 6;
    public static final int WORK_TICKS = 100;
    private static final int[] TOP_SLOTS = {INPUT, BLUEPRINT, TEMPLATE, COPY_BASE};
    private static final int[] SIDE_SLOTS = {FUEL};
    private static final int[] BOTTOM_SLOTS = {OUTPUT, FUEL};

    private NonNullList<ItemStack> items = NonNullList.withSize(SLOT_COUNT, ItemStack.EMPTY);
    private @Nullable Identifier selectedRecipe;
    private int remainingFuel, progress;

    LatheBlockEntity(BlockPos pos, BlockState state) { super(MachineLathe.ENTITY.get(), pos, state); }

    @Override protected Component getDefaultName() { return Component.translatable("block.beatjapgun.machine_lathe"); }
    @Override public int getContainerSize() { return SLOT_COUNT; }
    @Override protected NonNullList<ItemStack> getItems() { return items; }
    @Override protected void setItems(NonNullList<ItemStack> items) { this.items = items; }

    @Override protected AbstractContainerMenu createMenu(int id, Inventory inventory) {
        return new LatheMenu(id, inventory, this, ((ServerLevel) getLevel()).recipeAccess());
    }

    @Override public void writeClientSideData(AbstractContainerMenu menu, RegistryFriendlyByteBuf buffer) {
        ((LatheMenu) menu).writeRecipes(buffer);
    }

    public @Nullable Identifier selectedRecipeId() { return selectedRecipe; }
    int progress() { return progress; }
    int remainingFuelTicks() { return remainingFuel; }
    boolean isPowered() { return getLevel() instanceof ServerLevel server && server.hasNeighborSignal(worldPosition); }

    public boolean selectRecipe(Identifier id) {
        if (!(getLevel() instanceof ServerLevel server) || findRecipe(server.recipeAccess(), id) == null) return false;
        if (!id.equals(selectedRecipe)) {
            selectedRecipe = id;
            progress = 0;
            server.blockEntityChanged(worldPosition);
        }
        return true;
    }

    static @Nullable LatheRecipe findRecipe(RecipeManager recipes, @Nullable Identifier id) {
        if (id == null) return null;
        var holder = recipes.byKey(ResourceKey.create(Registries.RECIPE, id)).orElse(null);
        return holder != null && holder.value() instanceof LatheRecipe lathe ? lathe : null;
    }

    void tick(ServerLevel level, BlockPos pos, BlockState state) {
        int oldProgress = progress, oldFuel = remainingFuel;
        boolean active = false;
        var recipe = findRecipe(level.recipeAccess(), selectedRecipe);
        var input = new LatheRecipe.Input(getItem(INPUT), getItem(BLUEPRINT), getItem(TEMPLATE), getItem(COPY_BASE));
        if (recipe == null || !recipe.matches(input, level)) {
            progress = 0;
        } else if (!level.hasNeighborSignal(pos)) {
            var result = recipe.assemble(input);
            if (result.isItemEnabled(level.enabledFeatures()) && canOutput(result)) {
                if (remainingFuel == 0) refuel(level, pos);
                active = remainingFuel > 0;
            }
            if (active) {
                remainingFuel--;
                if (++progress == WORK_TICKS) {
                    progress = 0;
                    finish(recipe, result);
                }
            }
        }
        if (active != state.getValue(MachineLathe.ACTIVE))
            level.setBlock(pos, state.setValue(MachineLathe.ACTIVE, active), Block.UPDATE_CLIENTS);
        if (progress != oldProgress || remainingFuel != oldFuel) level.blockEntityChanged(pos);
    }

    private boolean canOutput(ItemStack result) {
        var output = getItem(OUTPUT);
        return (output.isEmpty() || ItemStack.isSameItemSameComponents(output, result))
                && output.getCount() + result.getCount() <= getMaxStackSize(result);
    }

    private void finish(LatheRecipe recipe, ItemStack result) {
        getItem(INPUT).shrink(recipe.input().count());
        if (recipe.copyBase().isPresent()) {
            getItem(TEMPLATE).shrink(1);
            getItem(COPY_BASE).shrink(recipe.copyBase().get().count());
        }
        var output = getItem(OUTPUT);
        if (output.isEmpty()) items.set(OUTPUT, result);
        else output.grow(result.getCount());
        setChanged();
    }

    private void refuel(ServerLevel level, BlockPos pos) {
        var fuel = getItem(FUEL);
        if (!fuel.has(DataComponents.COOKING_FUEL)) return;
        remainingFuel = Math.max(0, ResolvableInt.getFromItem(
                fuel, DataComponents.COOKING_FUEL, CookingFuel::burnTime, getLootContext(level), 0));
        if (remainingFuel == 0) return;
        var remainder = fuel.getItem().getCraftingRemainder();
        fuel.shrink(1);
        if (remainder != null) {
            if (fuel.isEmpty()) items.set(FUEL, remainder.create());
            else Containers.dropItemStack(level, pos.getX(), pos.getY(), pos.getZ(), remainder.create());
        }
    }

    int outputSignal() {
        var output = getItem(OUTPUT);
        return output.isEmpty() ? 0 : 1 + Mth.floor(14F * output.getCount() / getMaxStackSize(output));
    }

    @Override public int[] getSlotsForFace(Direction side) {
        return switch (side) {
            case UP -> TOP_SLOTS;
            case DOWN -> BOTTOM_SLOTS;
            default -> SIDE_SLOTS;
        };
    }

    @Override public boolean canPlaceItemThroughFace(int slot, ItemStack stack, @Nullable Direction side) {
        if (side == Direction.DOWN) return false;
        if (slot == FUEL) return side != Direction.UP && stack.has(DataComponents.COOKING_FUEL);
        if (side != null && side != Direction.UP) return false;
        if (!(getLevel() instanceof ServerLevel server)) return false;
        var recipe = findRecipe(server.recipeAccess(), selectedRecipe);
        if (recipe == null) return false;
        return switch (slot) {
            case INPUT -> recipe.input().ingredient().test(stack);
            case BLUEPRINT -> recipe.acceptsBlueprint(stack);
            case TEMPLATE -> recipe.copyBase().isPresent() && LatheRecipe.isOrdnanceTemplate(stack);
            case COPY_BASE -> recipe.copyBase().filter(base -> base.ingredient().test(stack)).isPresent();
            default -> false;
        };
    }

    @Override public boolean canTakeItemThroughFace(int slot, ItemStack stack, Direction side) {
        return side == Direction.DOWN && (slot == OUTPUT || (slot == FUEL && stack.is(ItemTags.FURNACE_FUEL_BOTTOM_TAKEABLE)));
    }

    @Override protected void saveAdditional(ValueOutput output) {
        super.saveAdditional(output);
        ContainerHelper.saveAllItems(output, items);
        output.storeNullable("selected_recipe", Identifier.CODEC, selectedRecipe);
        output.putInt("fuel_ticks", remainingFuel);
        output.putInt("progress", progress);
    }

    @Override protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        items = NonNullList.withSize(SLOT_COUNT, ItemStack.EMPTY);
        ContainerHelper.loadAllItems(input, items);
        selectedRecipe = input.read("selected_recipe", Identifier.CODEC).orElse(null);
        remainingFuel = Math.max(0, input.getIntOr("fuel_ticks", 0));
        progress = Mth.clamp(input.getIntOr("progress", 0), 0, WORK_TICKS - 1);
    }
}
