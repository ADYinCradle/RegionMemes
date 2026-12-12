package dev.beatjapgun.industry;

import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.ItemTags;
import net.minecraft.util.Mth;
import net.minecraft.world.Containers;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.CookingFuel;
import net.minecraft.world.item.crafting.RecipeManager;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.level.storage.loot.LootContext;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.level.storage.loot.providers.number.ints.ResolvableInt;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;

public final class LatheBlockEntity extends PoweredContainerBlockEntity {
    public static final int INPUT = 0, FUEL = 1, OUTPUT = 2, BLUEPRINT = 3, TEMPLATE = 4, COPY_BASE = 5;
    static final int SLOT_COUNT = 6;
    public static final int WORK_TICKS = 100;
    public static final int FE_PER_TICK = 40;
    private static final int ELECTRIC_WORK = 2;
    private static final int CAPACITY = 2 * WORK_TICKS / ELECTRIC_WORK * FE_PER_TICK;
    private static final int[] TOP_SLOTS = {INPUT, BLUEPRINT, TEMPLATE, COPY_BASE};
    private static final int[] SIDE_SLOTS = {FUEL};
    private static final int[] BOTTOM_SLOTS = {OUTPUT, FUEL};

    private @Nullable Identifier selectedRecipe;
    private int remainingFuel, progress;

    LatheBlockEntity(BlockPos pos, BlockState state) {
        super(MachineLathe.ENTITY.get(), pos, state, SLOT_COUNT, CAPACITY, FE_PER_TICK);
    }

    @Override protected AbstractContainerMenu createMenu(int id, Inventory inventory) {
        return new LatheMenu(id, inventory, this, ((ServerLevel) getLevel()).recipeAccess());
    }

    @Override public void writeClientSideData(AbstractContainerMenu menu, RegistryFriendlyByteBuf buffer) {
        ((LatheMenu) menu).writeRecipes(buffer);
    }

    public @Nullable Identifier selectedRecipeId() { return selectedRecipe; }
    int progress() { return progress; }
    // The worker checks available work before fetching more fuel.
    int remainingFuelTicks() { return remainingFuel + energyStorage().getAmountAsInt() / FE_PER_TICK * ELECTRIC_WORK; }
    boolean isPowered() { return getLevel() instanceof ServerLevel server && server.hasNeighborSignal(worldPosition); }

    public boolean selectRecipe(Identifier id) {
        if (isDamaged() || !(getLevel() instanceof ServerLevel server) || findRecipe(server.recipeAccess(), id) == null) return false;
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

    @Override protected void tickMachine(ServerLevel level, BlockState state) {
        if (level.hasNeighborSignal(worldPosition)) {
            setActive(level, false);
            return;
        }
        var recipe = findRecipe(level.recipeAccess(), selectedRecipe);
        var input = new LatheRecipe.Input(getItem(INPUT), getItem(BLUEPRINT), getItem(TEMPLATE), getItem(COPY_BASE));
        if (recipe == null || !recipe.matches(input, level)) {
            if (progress > 0) {
                progress = 0;
                level.blockEntityChanged(worldPosition);
            }
            setActive(level, false);
            return;
        }
        var result = recipe.assemble(input);
        boolean active = result.isItemEnabled(level.enabledFeatures()) && canOutput(result) && advance(level);
        if (progress >= WORK_TICKS) {
            progress = 0;
            finish(recipe, result);
        }
        setActive(level, active);
    }

    private boolean advance(ServerLevel level) {
        // One unit is an old fuel tick, so a change of drive never rounds partial work.
        if (consumeEnergy(FE_PER_TICK)) {
            progress += ELECTRIC_WORK;
        } else {
            if (remainingFuel == 0 && !refuel(level, worldPosition)) return false;
            remainingFuel--;
            progress++;
            level.blockEntityChanged(worldPosition);
        }
        return true;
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

    private boolean refuel(ServerLevel level, BlockPos pos) {
        var fuel = getItem(FUEL);
        if (!fuel.has(DataComponents.COOKING_FUEL)) return false;
        var params = new LootParams.Builder(level)
                .withParameter(LootContextParams.BLOCK_STATE, getBlockState())
                .withParameter(LootContextParams.BLOCK_ENTITY, this)
                .withParameter(LootContextParams.ORIGIN, Vec3.atCenterOf(pos))
                .withParameter(LootContextParams.CONTAINER, this)
                .create(LootContextParamSets.CONTAINER_PROCESS);
        remainingFuel = Math.max(0, ResolvableInt.getFromItem(
                fuel, DataComponents.COOKING_FUEL, CookingFuel::burnTime, new LootContext.Builder(params).create(Optional.empty()), 0));
        if (remainingFuel == 0) return false;
        var remainder = fuel.getItem().getCraftingRemainder();
        fuel.shrink(1);
        if (remainder != null) {
            if (fuel.isEmpty()) items.set(FUEL, remainder.create());
            else Containers.dropItemStack(level, pos.getX(), pos.getY(), pos.getZ(), remainder.create());
        }
        return true;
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
        output.storeNullable("selected_recipe", Identifier.CODEC, selectedRecipe);
        output.putInt("fuel_ticks", remainingFuel);
        output.putInt("progress", progress);
    }

    @Override protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        selectedRecipe = input.read("selected_recipe", Identifier.CODEC).orElse(null);
        remainingFuel = Math.max(0, input.getIntOr("fuel_ticks", 0));
        progress = Mth.clamp(input.getIntOr("progress", 0), 0, WORK_TICKS - 1);
    }
}
