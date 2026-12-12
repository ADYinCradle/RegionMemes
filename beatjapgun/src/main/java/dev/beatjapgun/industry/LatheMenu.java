package dev.beatjapgun.industry;

import dev.beatjapgun.power.io.menu.MachineIOMenu;
import java.util.Comparator;
import java.util.List;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.resources.Identifier;
import net.minecraft.world.Container;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.SimpleContainerData;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.RecipeManager;
import org.jspecify.annotations.Nullable;

import static dev.beatjapgun.industry.LatheBlockEntity.*;

public final class LatheMenu extends MachineIOMenu {
    private static final int SELECTED = 0, PROGRESS = 1, PAUSED = 2, ENERGY = 3, DAMAGED = 4, FUELED = 5, DATA_COUNT = 6;

    public record Entry(Identifier id, LatheRecipe recipe) {
        static final StreamCodec<RegistryFriendlyByteBuf, Entry> CODEC = StreamCodec.composite(
                Identifier.STREAM_CODEC, Entry::id, LatheRecipe.STREAM_CODEC, Entry::recipe, Entry::new);
    }

    private static final StreamCodec<RegistryFriendlyByteBuf, List<Entry>> RECIPES =
            Entry.CODEC.apply(ByteBufCodecs.list());

    private final @Nullable LatheBlockEntity lathe;
    private final @Nullable RecipeManager source;
    private final List<Entry> recipes;
    private final ContainerData data;

    LatheMenu(int id, Inventory inventory, RegistryFriendlyByteBuf buffer) {
        this(id, inventory, new SimpleContainer(SLOT_COUNT), null, null, RECIPES.decode(buffer));
        data.set(SELECTED, -1);
    }

    LatheMenu(int id, Inventory inventory, LatheBlockEntity lathe, RecipeManager source) {
        this(id, inventory, lathe, lathe, source, source.getRecipes().stream()
                .filter(holder -> holder.value() instanceof LatheRecipe)
                .map(holder -> new Entry(holder.id().identifier(), (LatheRecipe) holder.value()))
                .sorted(Comparator.comparing(Entry::id)).toList());
    }

    private LatheMenu(int id, Inventory inventory, Container container, @Nullable LatheBlockEntity lathe,
                      @Nullable RecipeManager source, List<Entry> recipes) {
        super(MachineLathe.MENU.get(), id, lathe);
        this.lathe = lathe;
        this.source = source;
        this.recipes = List.copyOf(recipes);
        data = lathe == null ? new SimpleContainerData(DATA_COUNT) : new ContainerData() {
            @Override public int get(int index) {
                return switch (index) {
                    case SELECTED -> selectedIndex(lathe.selectedRecipeId());
                    case PROGRESS -> lathe.progress();
                    case PAUSED -> lathe.isPowered() ? 1 : 0;
                    case ENERGY -> lathe.energyStorage().getAmountAsInt();
                    case DAMAGED -> lathe.isDamaged() ? 1 : 0;
                    case FUELED -> lathe.remainingFuelTicks() > 0 ? 1 : 0;
                    default -> throw new IndexOutOfBoundsException(index);
                };
            }
            @Override public void set(int index, int value) {}
            @Override public int getCount() { return DATA_COUNT; }
        };
        addMachineSlot(container, INPUT, 21, 43);
        addMachineSlot(container, FUEL, 21, 62);
        addMachineSlot(container, OUTPUT, 141, 47);
        addMachineSlot(container, BLUEPRINT, 21, 81);
        addMachineSlot(container, TEMPLATE, 131, 81);
        addMachineSlot(container, COPY_BASE, 151, 81);
        addStandardInventorySlots(inventory, 8, 120);
        addDataSlots(data);
        addFaceData();
    }

    private void addMachineSlot(Container container, int slot, int x, int y) {
        addSlot(new Slot(container, slot, x, y) {
            @Override public boolean mayPlace(ItemStack stack) {
                return switch (slot) {
                    case INPUT -> recipes.stream().anyMatch(entry -> entry.recipe.input().ingredient().test(stack));
                    case FUEL -> stack.has(DataComponents.COOKING_FUEL);
                    case BLUEPRINT -> LatheRecipe.isBlueprint(stack);
                    case TEMPLATE -> LatheRecipe.isOrdnanceTemplate(stack);
                    case COPY_BASE -> recipes.stream().anyMatch(entry ->
                            entry.recipe.copyBase().filter(base -> base.ingredient().test(stack)).isPresent());
                    default -> false;
                };
            }
        });
    }

    void writeRecipes(RegistryFriendlyByteBuf buffer) { RECIPES.encode(buffer, recipes); }
    public List<Entry> recipes() { return recipes; }
    public int selectedRecipeIndex() { return data.get(SELECTED); }
    public int progress() { return data.get(PROGRESS); }
    public boolean paused() { return data.get(PAUSED) != 0; }
    public int energy() { return data.get(ENERGY); }
    public boolean damaged() { return data.get(DAMAGED) != 0; }
    public boolean fueled() { return data.get(FUELED) != 0; }

    public boolean missingIngredient(int slot) {
        var recipe = recipes.get(selectedRecipeIndex()).recipe();
        var stack = getSlot(slot).getItem();
        return switch (slot) {
            case INPUT -> !recipe.input().test(stack);
            case BLUEPRINT -> recipe.blueprint().isPresent() && !recipe.acceptsBlueprint(stack);
            case TEMPLATE -> recipe.copyBase().isPresent() && !LatheRecipe.isOrdnanceTemplate(stack);
            case COPY_BASE -> recipe.copyBase().isPresent() && !recipe.copyBase().get().test(stack);
            default -> false;
        };
    }

    private int selectedIndex(@Nullable Identifier id) {
        if (id != null) for (int i = 0; i < recipes.size(); i++) if (recipes.get(i).id().equals(id)) return i;
        return -1;
    }

    @Override public boolean stillValid(Player player) {
        return lathe == null || (lathe.stillValid(player) && player.level().recipeAccess() == source);
    }

    @Override public boolean clickMenuButton(Player player, int index) {
        if (index < 0) return super.clickMenuButton(player, index);
        if (lathe == null || index >= recipes.size() || !stillValid(player) || !lathe.canOpen(player)) return false;
        return lathe.selectRecipe(recipes.get(index).id());
    }

    @Override public ItemStack quickMoveStack(Player player, int index) {
        var slot = slots.get(index);
        if (!slot.hasItem()) return ItemStack.EMPTY;
        var stack = slot.getItem();
        var original = stack.copy();
        if (index < SLOT_COUNT) {
            if (!moveItemStackTo(stack, SLOT_COUNT, slots.size(), true)) return ItemStack.EMPTY;
        } else if (!moveItemStackTo(stack, 0, OUTPUT, false) && !moveItemStackTo(stack, OUTPUT + 1, SLOT_COUNT, false)) {
            int hotbar = slots.size() - 9;
            if (!(index < hotbar ? moveItemStackTo(stack, hotbar, slots.size(), false)
                    : moveItemStackTo(stack, SLOT_COUNT, hotbar, false))) return ItemStack.EMPTY;
        }
        if (stack.isEmpty()) slot.setByPlayer(ItemStack.EMPTY);
        else slot.setChanged();
        slot.onTake(player, stack);
        return original;
    }
}
