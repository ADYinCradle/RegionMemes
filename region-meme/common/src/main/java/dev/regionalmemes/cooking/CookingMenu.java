package dev.regionalmemes.cooking;

import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Prediction;
import net.minecraft.world.Container;
import net.minecraft.world.MenuProvider;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.DataSlot;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.RecipePropertySet;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;

public final class CookingMenu extends AbstractContainerMenu {
    public static final int RESULT_SLOT = 2;
    public static final int RETURN_SLOT = 3;
    public static final int UTENSIL_SLOTS = 4;
    public static final int START = 0;
    public static final int COLLECT = KitchenNetwork.MAX_BLOCKS + 1;
    public static final int IDLE = 0, RUNNING = 1, READY = 2, PAUSED = 3;
    private static final int HOTBAR_START = UTENSIL_SLOTS + 27;

    public record Tab(BlockPos pos, Block block) {
        static final StreamCodec<RegistryFriendlyByteBuf, List<Tab>> LIST_CODEC = StreamCodec.composite(
                BlockPos.STREAM_CODEC, Tab::pos, ByteBufCodecs.registry(Registries.BLOCK), Tab::block,
                Tab::new).apply(ByteBufCodecs.list());

        public CookingRecipe.Technique method() { return ((KitchenUtensilBlock) block).method; }
    }

    private final List<Tab> tabs;
    private final int selected;
    private final Level level;
    private final Player owner;
    private final EntryPoint anchor;
    private final KitchenUtensilEntity station;
    private final DataSlot assembled = DataSlot.standalone();
    private final List<DataSlot> status;
    private List<BlockPos> route = List.of();
    private long nextScan;
    private final DataSlot action = DataSlot.standalone();
    private final DataSlot cold = DataSlot.standalone();
    private final DataSlot available = DataSlot.standalone();
    private final DataSlot remaining = DataSlot.standalone();
    private final DataSlot duration = DataSlot.standalone();

    public CookingMenu(int id, Inventory inventory, RegistryFriendlyByteBuf buffer) {
        this(id, inventory, null, null, Tab.LIST_CODEC.decode(buffer), buffer.readVarInt());
    }

    // Reach is measured at the block that was opened, even when viewing a different station.
    private record EntryPoint(BlockPos pos, KitchenUtensilEntity utensil) {
        boolean valid(Level level, Player player) {
            if (!level.hasChunkAt(pos)) return false;
            return utensil != null ? Container.stillValidBlockEntity(utensil, player)
                    : level.getBlockState(pos).is(Kitchen.COUNTER.get()) && player.isWithinBlockInteractionRange(pos, 4.0);
        }
    }

    static CookingMenu openAt(int id, Inventory inventory, KitchenUtensilEntity utensil) {
        var pos = utensil.getBlockPos();
        return new CookingMenu(id, inventory, new EntryPoint(pos, utensil), utensil,
                KitchenNetwork.discover(inventory.player.level(), pos));
    }

    static MenuProvider atCounter(Level level, BlockPos pos) {
        var network = KitchenNetwork.discover(level, pos);
        for (var tab : network.tabs) {
            if (level.getBlockEntity(tab.pos()) instanceof KitchenUtensilEntity target)
                return provider(new EntryPoint(pos.immutable(), null), target, network, ItemStack.EMPTY);
        }
        return null;
    }

    private CookingMenu(int id, Inventory inventory, EntryPoint anchor, KitchenUtensilEntity station, KitchenNetwork network) {
        this(id, inventory, anchor, station, network.tabs, network.tabs.indexOf(new Tab(station.getBlockPos(), station.getBlockState().getBlock())));
        route = network.pathTo(station.getBlockPos());
        assembled.set(network.hasCounter && tabs.size() >= 2 ? 1 : 0);
        updateStatus();
    }

    private CookingMenu(int id, Inventory inventory, EntryPoint anchor, KitchenUtensilEntity station, List<Tab> tabs, int selected) {
        super(Kitchen.MENU.get(), id);
        this.tabs = List.copyOf(tabs);
        this.selected = selected;
        this.anchor = anchor;
        this.station = station;
        this.owner = inventory.player;
        this.level = owner.level();
        this.nextScan = level.getGameTime() + 20;
        var storage = station == null ? new SimpleContainer(UTENSIL_SLOTS) : station.items;
        var method = currentTab().method();
        addInput(storage, 0, 25, method.ingredients);
        addInput(storage, 1, 77, method.seasonings);
        addOutput(storage, RESULT_SLOT, 137, 33);
        addOutput(storage, RETURN_SLOT, 26, 63);
        addStandardInventorySlots(inventory, 8, 101);
        action.set(method.ordinal());
        addDataSlot(action);
        addDataSlot(cold);
        addDataSlot(available);
        addDataSlot(remaining);
        addDataSlot(duration);
        addDataSlot(assembled);
        status = tabs.stream().map(tab -> addDataSlot(DataSlot.standalone())).toList();
    }

    void writeTabs(RegistryFriendlyByteBuf buffer) {
        Tab.LIST_CODEC.encode(buffer, tabs);
        buffer.writeVarInt(selected);
    }

    private void addInput(Container storage, int slot, int x, ResourceKey<RecipePropertySet> accepted) {
        addSlot(new Slot(storage, slot, x, 33) {
            @Override
            public boolean mayPlace(ItemStack stack) {
                if (working()) return false;
                return level.recipeAccess().propertySet(accepted).test(stack)
                        || (slot == 1 && currentTab().method() == CookingRecipe.Technique.PLATE && stack.has(DataComponents.FOOD));
            }
            @Override
            public boolean mayPickup(Player player) { return !working(); }
        });
    }

    private void addOutput(Container storage, int slot, int x, int y) {
        addSlot(new Slot(storage, slot, x, y) {
            @Override
            public boolean mayPlace(ItemStack stack) { return false; }

            @Override
            public boolean isActive() {
                return slot != RETURN_SLOT || hasItem() || switch (currentTab().method()) {
                    case MIX, FRY, FERMENT, BOIL, PRESS -> true;
                    default -> false;
                };
            }
        });
    }

    public List<Tab> tabs() { return tabs; }
    public Tab currentTab() { return tabs.get(selected); }
    public boolean assembled() { return assembled.get() != 0; }
    public int stateAt(int index) { return status.get(index).get(); }
    public int readyCount() { return (int) status.stream().filter(s -> s.get() == READY).count(); }

    private void updateStatus() {
        for (int i = 0; i < tabs.size(); i++) {
            var pos = tabs.get(i).pos();
            int state = IDLE;
            if (level.hasChunkAt(pos) && level.getBlockEntity(pos) instanceof KitchenUtensilEntity device) {
                if (device.outputReady()) state = READY;
                else if (device.busy()) state = device.missingCondition(device.activeMethod()) == 0 ? RUNNING : PAUSED;
            }
            status.get(i).set(state);
        }
    }
    public static int tabButton(int index) { return index + 1; }
    public CookingRecipe.Technique action() { return CookingRecipe.Technique.values()[action.get()]; }
    public boolean needsHeat() { return cold.get() == 1; }
    public int missingCondition() { return cold.get(); }
    public boolean canStart() { return available.get() != 0; }
    public boolean working() { return station == null ? duration.get() > 0 : station.busy(); }
    public int progress(int width) {
        return duration.get() == 0 ? 0 : width * (duration.get() - remaining.get()) / duration.get();
    }

    @Override
    public void broadcastChanges() {
        if (station != null && level instanceof ServerLevel server) {
            var recipe = station.preview(server);
            var method = station.activeMethod();
            if (recipe != null) method = recipe.value().technique();
            else if (!station.busy()) method = CookingRecipe.suggestTechnique(station.method(), getSlot(0).getItem(), level);
            int missing = station.missingCondition(method);
            cold.set(missing);
            available.set(recipe != null && missing == 0 ? 1 : 0);
            action.set(method.ordinal());
            remaining.set(station.remaining());
            duration.set(station.duration());
            if (owner instanceof ServerPlayer player && player.containerMenu == this && level.getGameTime() >= nextScan) {
                nextScan = level.getGameTime() + 20;
                if (station.isRemoved() || !anchor.valid(level, player)) return;
                var network = KitchenNetwork.discover(level, anchor.pos());
                assembled.set(network.hasCounter && network.tabs.size() >= 2 ? 1 : 0);
                route = network.pathTo(station.getBlockPos());
                if (!route.isEmpty() && !tabs.equals(network.tabs)) {
                    switchTo(player, station, network);
                    return;
                }
            }
            if (level.getGameTime() % 5 == 0) updateStatus();
        }
        super.broadcastChanges();
    }

    @Override
    public boolean stillValid(Player player) {
        if (station == null) return true;
        if (player != owner || player.level() != level || !anchor.valid(level, player)
                || station.isRemoved() || !level.hasChunkAt(station.getBlockPos()) || level.getBlockEntity(station.getBlockPos()) != station) return false;
        if (station == anchor.utensil()) return true;
        if (!route.isEmpty() && route.stream().allMatch(pos -> KitchenNetwork.kitchenBlock(level, pos))) return true;
        route = KitchenNetwork.discover(level, anchor.pos()).pathTo(station.getBlockPos());
        return !route.isEmpty();
    }

    @Override
    public boolean clickMenuButton(Player player, int button) {
        if (!(level instanceof ServerLevel server) || !stillValid(player)) return false;
        if (button == START) {
            boolean started = station.start(server, player);
            broadcastChanges();
            return started;
        }
        if (!(player instanceof ServerPlayer viewer) || viewer.containerMenu != this) return false;
        if (button == COLLECT) return collect(viewer);
        int index = button - 1;
        if (index < 0 || index >= tabs.size() || index == selected) return false;
        var tab = tabs.get(index);
        var network = KitchenNetwork.discover(level, anchor.pos());
        return network.tabs.contains(tab) && level.getBlockEntity(tab.pos()) instanceof KitchenUtensilEntity target
                && switchTo(viewer, target, network);
    }

    private boolean collect(ServerPlayer player) {
        // A stale tab list must never reach a station disconnected after the last client sync.
        var network = KitchenNetwork.discover(level, anchor.pos());
        if (!network.hasCounter || network.tabs.size() < 2 || !network.tabs.equals(tabs)) return false;
        int taken = 0;
        for (var tab : network.tabs) {
            if (!(level.getBlockEntity(tab.pos()) instanceof KitchenUtensilEntity device)) continue;
            for (int slot = RESULT_SLOT; slot <= RETURN_SLOT; slot++) {
                var output = device.items.getItem(slot);
                if (output.isEmpty()) continue;
                var rest = output.copy();
                if (!moveItemStackTo(rest, UTENSIL_SLOTS, slots.size(), true)) continue;
                int count = output.getCount() - rest.getCount();
                device.items.removeItem(slot, count);
                taken += count;
            }
        }
        updateStatus();
        broadcastChanges();
        player.sendOverlayMessage(Component.translatable(
                readyCount() > 0 ? "gui.regional_memes.cooking.full" : "gui.regional_memes.cooking.collected", taken));
        return taken > 0;
    }

    private boolean switchTo(ServerPlayer player, KitchenUtensilEntity target, KitchenNetwork network) {
        // Vanilla returns the cursor stack on close. Transfer it to the replacement menu exactly once instead.
        var carried = getCarried();
        setCarried(ItemStack.EMPTY);
        var opened = player.openMenu(provider(anchor, target, network, carried));
        if (opened.isEmpty()) {
            if (player.containerMenu == this) setCarried(carried);
            else player.getInventory().placeItemBackInInventory(carried, Prediction.SERVER_ONLY);
        }
        return opened.isPresent();
    }

    private static MenuProvider provider(EntryPoint anchor, KitchenUtensilEntity target, KitchenNetwork network, ItemStack carried) {
        return new MenuProvider() {
            @Override
            public Component getDisplayName() { return target.getDisplayName(); }
            @Override
            public CookingMenu createMenu(int id, Inventory inventory, Player viewer) {
                var next = new CookingMenu(id, inventory, anchor, target, network);
                next.setCarried(carried);
                return next;
            }
            @Override
            public boolean shouldTriggerClientSideContainerClosingOnOpen() { return false; }
            @Override
            public void writeClientSideData(ServerPlayer viewer, AbstractContainerMenu menu, RegistryFriendlyByteBuf buffer) {
                ((CookingMenu) menu).writeTabs(buffer);
            }
        };
    }

    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        if (index < 0 || index >= slots.size() || !stillValid(player)) return ItemStack.EMPTY;
        var slot = getSlot(index);
        var stack = slot.getItem();
        if (stack.isEmpty() || !slot.mayPickup(player)) return ItemStack.EMPTY;
        var before = stack.copy();
        boolean moved;
        if (index < UTENSIL_SLOTS) {
            moved = moveItemStackTo(stack, UTENSIL_SLOTS, slots.size(), true);
        } else if (getSlot(0).mayPlace(stack) || getSlot(1).mayPlace(stack)) {
            moved = moveItemStackTo(stack, 0, RESULT_SLOT, false);
        } else if (index < HOTBAR_START) {
            moved = moveItemStackTo(stack, HOTBAR_START, slots.size(), false);
        } else {
            moved = moveItemStackTo(stack, UTENSIL_SLOTS, HOTBAR_START, false);
        }
        if (!moved) return ItemStack.EMPTY;
        if (stack.isEmpty()) slot.setByPlayer(ItemStack.EMPTY);
        else slot.setChanged();
        slot.onTake(player, stack);
        return before;
    }
}
