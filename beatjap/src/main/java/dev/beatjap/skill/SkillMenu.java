package dev.beatjap.skill;

import dev.beatjap.Beatjap;
import java.util.Map;
import java.util.function.Predicate;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.ContainerHelper;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.flag.FeatureFlags;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.inventory.DataSlot;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.neoforged.neoforge.common.Tags;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class SkillMenu extends AbstractContainerMenu {
    static final DeferredRegister<MenuType<?>> MENUS = DeferredRegister.create(Registries.MENU, Beatjap.MOD_ID);
    public static final DeferredHolder<MenuType<?>, MenuType<SkillMenu>> TYPE = MENUS.register("skills",
            () -> new MenuType<>((id, inventory) -> new SkillMenu(id, ContainerLevelAccess.NULL), FeatureFlags.VANILLA_SET));
    private static final Skill[] SKILLS = Skill.values();
    public static final int REQUEST = SKILLS.length;
    public static final int CONFIRM = REQUEST + 1;
    public static final int CANCEL = REQUEST + 2;
    private static final Predicate<ItemStack> STAR = stack -> stack.is(Items.NETHER_STAR);
    private static final Predicate<ItemStack> INGOT = stack -> stack.is(Tags.Items.INGOTS_NETHERITE);
    private final ContainerLevelAccess table;
    private final DataSlot reset = addDataSlot(DataSlot.standalone());

    private SkillMenu(int id, ContainerLevelAccess table) {
        super(TYPE.get(), id);
        this.table = table;
    }

    static void interact(PlayerInteractEvent.RightClickBlock event) {
        var player = event.getEntity();
        var pos = event.getPos();
        if (player.isSpectator() || !player.isShiftKeyDown() || !event.getItemStack().is(Items.PAPER)
                || !player.level().getBlockState(pos).is(Blocks.CRAFTING_TABLE)) return;
        if (player instanceof ServerPlayer serverPlayer) {
            var table = ContainerLevelAccess.create(serverPlayer.level(), pos);
            serverPlayer.openMenu(new SimpleMenuProvider((id, inventory, owner) -> new SkillMenu(id, table),
                    Component.translatable("skill.beatjap.title")));
        }
        event.setCanceled(true);
        event.setCancellationResult(InteractionResult.SUCCESS);
    }

    @Override
    public boolean stillValid(Player player) {
        return player.isAlive() && player.isHolding(Items.PAPER) && table.evaluate((level, pos) ->
                player.level() == level && player.isWithinBlockInteractionRange(pos, 0)
                        && level.getBlockState(pos).is(Blocks.CRAFTING_TABLE), true);
    }

    @Override public ItemStack quickMoveStack(Player player, int index) { return ItemStack.EMPTY; }

    public boolean confirming() { return reset.get() == 1; }
    public boolean missingMaterials() { return reset.get() == 2; }

    @Override
    public boolean clickMenuButton(Player player, int button) {
        if (!(player instanceof ServerPlayer owner)) return false;
        var data = SkillProgress.get(owner);
        if (confirming()) {
            if (button == CANCEL) {
                reset.set(0);
                return true;
            }
            if (button != CONFIRM) return false;
            if (!pay(owner.getInventory())) {
                reset.set(2);
                return true;
            }
            owner.inventoryMenu.broadcastChanges();
            owner.setData(Skills.PROGRESS, new SkillProgress(data.experience(), Map.of()));
        } else if (button == REQUEST && data.spent() > 0) {
            reset.set(1);
            return true;
        } else {
            if (button < 0 || button >= SKILLS.length || data.available() <= 0) return false;
            Skill skill = SKILLS[button];
            if (data.points(skill) == Skill.LIMIT) return false;
            owner.setData(Skills.PROGRESS, data.invest(skill));
        }
        reset.set(0);
        SkillAttributes.refresh(owner);
        return true;
    }

    private static boolean pay(Inventory inventory) {
        if (!inventory.contains(STAR) || ContainerHelper.clearOrCountMatchingItems(inventory, INGOT, 8, true) < 8) {
            return false;
        }
        ContainerHelper.clearOrCountMatchingItems(inventory, STAR, 1, false);
        ContainerHelper.clearOrCountMatchingItems(inventory, INGOT, 8, false);
        inventory.setChanged();
        return true;
    }
}
