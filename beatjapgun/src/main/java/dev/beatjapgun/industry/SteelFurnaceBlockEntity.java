package dev.beatjapgun.industry;

import dev.beatjapgun.power.PoweredMachineBlock;
import dev.beatjapgun.power.io.FaceMode;
import dev.beatjapgun.power.io.ItemFaces;
import dev.beatjapgun.power.io.MachineIO;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.NonNullList;
import net.minecraft.core.component.DataComponents;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.ContainerHelper;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.CookingFuel;
import net.minecraft.world.item.crafting.Recipe;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BaseContainerBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.level.storage.loot.providers.number.ints.ResolvableInt;
import org.jspecify.annotations.Nullable;

public final class SteelFurnaceBlockEntity extends BaseContainerBlockEntity implements MachineIO {
    public static final int INPUT_LEFT = 0, INPUT_RIGHT = 1, FUEL = 2, OUTPUT = 3;
    static final int SLOT_COUNT = 4;
    private static final int[] INPUT_SLOTS = {INPUT_LEFT, INPUT_RIGHT}, FUEL_SLOTS = {FUEL}, OUTPUT_SLOTS = {OUTPUT};
    private final ItemFaces faces = new ItemFaces(this, side -> switch (side) {
        case UP -> FaceMode.INPUT;
        case DOWN -> FaceMode.OUTPUT;
        default -> FaceMode.FUEL;
    }, INPUT_SLOTS, OUTPUT_SLOTS, FUEL_SLOTS);

    private NonNullList<ItemStack> items = NonNullList.withSize(SLOT_COUNT, ItemStack.EMPTY);
    private int burnTime, fuelDuration, progress, cookingTime;
    private @Nullable ResourceKey<Recipe<?>> activeRecipe;
    private boolean working;
    private final ContainerData menuData = new ContainerData() {
        @Override public int get(int index) {
            return switch (index) {
                case SteelFurnaceMenu.HEAT -> scaled(burnTime, fuelDuration, SteelFurnaceMenu.SCALE);
                case SteelFurnaceMenu.PROGRESS -> scaled(progress, cookingTime, SteelFurnaceMenu.SCALE);
                case SteelFurnaceMenu.DAMAGED -> getBlockState().getValue(PoweredMachineBlock.DAMAGED) ? 1 : 0;
                case SteelFurnaceMenu.RECIPE -> activeRecipe != null ? 1 : 0;
                case SteelFurnaceMenu.WORKING -> isWorking() ? 1 : 0;
                default -> throw new IndexOutOfBoundsException(index);
            };
        }

        @Override public void set(int index, int value) {}
        @Override public int getCount() { return SteelFurnaceMenu.DATA_COUNT; }
    };

    public SteelFurnaceBlockEntity(BlockPos pos, BlockState state) {
        super(SteelFurnaceBlock.BLOCK_ENTITY.get(), pos, state);
    }

    static void serverTick(Level level, BlockPos pos, BlockState state, SteelFurnaceBlockEntity furnace) {
        if (level instanceof ServerLevel server) {
            furnace.tick(server, pos, state);
            furnace.transferItems(server);
        }
    }

    private void tick(ServerLevel level, BlockPos pos, BlockState state) {
        int oldBurnTime = burnTime, oldProgress = progress, oldCookingTime = cookingTime;
        int oldSignal = comparatorSignal();
        var oldRecipe = activeRecipe;
        if (burnTime > 0) burnTime--;

        var input = new SteelSmeltingRecipe.Input(getItem(INPUT_LEFT), getItem(INPUT_RIGHT));
        var match = input.left().isEmpty() || input.right().isEmpty() ? null
                : level.recipeAccess().getRecipeFor(SteelFurnaceBlock.RECIPE_TYPE.get(), input, level, activeRecipe).orElse(null);
        var recipe = match == null ? null : match.value();
        activeRecipe = match == null ? null : match.id();
        cookingTime = recipe == null ? 0 : recipe.cookingTime();
        if (activeRecipe != oldRecipe || cookingTime != oldCookingTime) progress = 0;

        working = false;
        if (recipe != null) {
            ItemStack result = recipe.assemble(input);
            if (canFit(result)) {
                if (burnTime == 0) ignite(level, pos);
                if (burnTime > 0) {
                    working = true;
                    if (++progress >= cookingTime) {
                        smelt(recipe, input, result);
                        progress = 0;
                    }
                } else {
                    progress = Math.max(0, progress - 2);
                }
            }
        }

        boolean lit = burnTime > 0;
        boolean stateChanged = state.getValue(SteelFurnaceBlock.LIT) != lit;
        if (stateChanged) level.setBlock(pos, state.setValue(SteelFurnaceBlock.LIT, lit), Block.UPDATE_CLIENTS);
        if (stateChanged || burnTime != oldBurnTime || progress != oldProgress || cookingTime != oldCookingTime || activeRecipe != oldRecipe) {
            level.blockEntityChanged(pos);
        }
        if (comparatorSignal() != oldSignal) level.updateNeighbourForOutputSignal(pos, state.getBlock());
    }

    private boolean canFit(ItemStack result) {
        ItemStack output = getItem(OUTPUT);
        return (output.isEmpty() || ItemStack.isSameItemSameComponents(output, result))
                && result.getCount() <= getMaxStackSize(result) - output.getCount();
    }

    private void ignite(ServerLevel level, BlockPos pos) {
        ItemStack fuel = getItem(FUEL);
        if (!fuel.has(DataComponents.COOKING_FUEL)) return;
        int duration = ResolvableInt.getFromItem(fuel, DataComponents.COOKING_FUEL, CookingFuel::burnTime,
                getLootContext(level, fuel), 0);
        if (duration <= 0) return;

        burnTime = fuelDuration = duration;
        var remainder = fuel.getCraftingRemainder();
        fuel.shrink(1);
        if (remainder != null) {
            if (fuel.isEmpty()) items.set(FUEL, remainder.create());
            else Block.popResource(level, pos, remainder.create());
        }
    }

    private void smelt(SteelSmeltingRecipe recipe, SteelSmeltingRecipe.Input input, ItemStack result) {
        boolean inOrder = recipe.matchesInOrder(input);
        input.left().shrink(inOrder ? recipe.first().count() : recipe.second().count());
        input.right().shrink(inOrder ? recipe.second().count() : recipe.first().count());
        ItemStack output = getItem(OUTPUT);
        if (output.isEmpty()) items.set(OUTPUT, result);
        else output.grow(result.getCount());
    }

    public boolean isWorking() { return working && !isRemoved() && !getBlockState().getValue(PoweredMachineBlock.DAMAGED); }

    int remainingFuelTicks() { return burnTime; }

    int comparatorSignal() { return scaled(progress, cookingTime, 15); }

    private static int scaled(int value, int total, int scale) {
        return total == 0 ? 0 : (int) Math.min(scale, ((long) value * scale + total - 1) / total);
    }

    @Override public ItemFaces itemFaces() { return faces; }

    @Override public boolean canPlaceItem(int slot, ItemStack stack) {
        if (slot == FUEL) return stack.has(DataComponents.COOKING_FUEL);
        return (slot == INPUT_LEFT || slot == INPUT_RIGHT)
                && acceptsMaterial(stack, getItem(slot == INPUT_LEFT ? INPUT_RIGHT : INPUT_LEFT));
    }

    private boolean acceptsMaterial(ItemStack stack, ItemStack other) {
        if (!(level instanceof ServerLevel server)) return false;
        for (var holder : server.recipeAccess().getRecipes()) {
            if (holder.value() instanceof SteelSmeltingRecipe recipe && recipe.accepts(stack, other)) return true;
        }
        return false;
    }

    @Override public boolean acceptsInput(int slot, ItemStack stack, FaceMode mode) {
        // A full or mismatched material slot must not divert recipe coal into the fire.
        return canPlaceItem(slot, stack) && (slot != FUEL || mode == FaceMode.FUEL || !acceptsMaterial(stack, ItemStack.EMPTY));
    }

    @Override public int getContainerSize() { return SLOT_COUNT; }
    @Override protected NonNullList<ItemStack> getItems() { return items; }
    @Override protected void setItems(NonNullList<ItemStack> items) { this.items = items; }
    @Override protected Component getDefaultName() { return SteelFurnaceBlock.BLOCK.get().getName(); }
    @Override protected SteelFurnaceMenu createMenu(int id, Inventory inventory) {
        return new SteelFurnaceMenu(id, inventory, this, menuData);
    }

    @Override public ClientboundBlockEntityDataPacket getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }

    @Override public CompoundTag getUpdateTag(HolderLookup.Provider registries) { return faces.updateTag(); }

    @Override protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        faces.load(input);
        items = NonNullList.withSize(SLOT_COUNT, ItemStack.EMPTY);
        ContainerHelper.loadAllItems(input, items);
        burnTime = Math.max(0, input.getIntOr("burn_time", 0));
        fuelDuration = Math.max(burnTime, input.getIntOr("fuel_duration", 0));
        cookingTime = Math.max(0, input.getIntOr("cooking_time", 0));
        progress = Math.clamp(input.getIntOr("progress", 0), 0, Math.max(0, cookingTime - 1));
        activeRecipe = input.read("active_recipe", Recipe.KEY_CODEC).orElse(null);
    }

    @Override protected void saveAdditional(ValueOutput output) {
        super.saveAdditional(output);
        faces.save(output);
        ContainerHelper.saveAllItems(output, items);
        output.putInt("burn_time", burnTime);
        output.putInt("fuel_duration", fuelDuration);
        output.putInt("cooking_time", cookingTime);
        output.putInt("progress", progress);
        if (activeRecipe != null) output.store("active_recipe", Recipe.KEY_CODEC, activeRecipe);
    }
}
