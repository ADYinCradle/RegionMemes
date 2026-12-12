package dev.beatjapgun.checks;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.MaterialTier;
import dev.beatjapgun.melee.MeleeItems;
import dev.beatjapgun.melee.OfficerSword;
import dev.beatjapgun.melee.OfficerSword.Tassel;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.SubmitNodeStorage;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.client.resources.model.geometry.ItemQuads;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.Identifier;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.decoration.GlowItemFrame;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Blocks;

final class OfficerSwordClientChecks {
    private static final List<String> VIEWS = List.of("frames", "first-person", "third-person");
    private static int view, fov;

    private static ItemStack sword(Tassel tassel, MaterialTier tier) {
        var stack = MeleeItems.OFFICER_SWORD.toStack();
        stack.set(OfficerSword.TASSEL.get(), tassel);
        if (tier != MaterialTier.FACTORY) stack.set(Armory.MATERIAL_TIER.get(), tier);
        return stack;
    }

    static List<ItemStack> samples() {
        return List.of(MeleeItems.OFFICER_SWORD.toStack(), sword(Tassel.COMPANY, MaterialTier.DIAMOND),
                sword(Tassel.GENERAL, MaterialTier.STAR));
    }

    static void verifyLayers(ItemStackRenderState state, ItemStack stack, ItemDisplayContext context, Identifier base) {
        var sprites = new HashSet<Identifier>();
        state.submit(new PoseStack(), new SubmitNodeStorage() {
            @Override public void submitItem(PoseStack pose, ItemDisplayContext display, int light, int overlay,
                    int outline, int[] tints, ItemQuads quads, ItemStackRenderState.FoilType foil) {
                for (var quad : quads.all()) sprites.add(quad.materialInfo().sprite().contents().name());
            }
        }, 0, 0, 0);
        boolean gui = context == ItemDisplayContext.GUI;
        String suffix = OfficerSword.sheathed(stack) ? "_sheathed" : "_drawn";
        String path = "item/officer_sword_variants/" + (gui ? "icon_" : "");
        var expected = new HashSet<Identifier>();
        expected.add(base);
        var tassel = stack.get(OfficerSword.TASSEL.get());
        if (tassel != null) expected.add(Armory.id(path + "tassel_" + tassel.getSerializedName()));
        var tier = MaterialTier.of(stack);
        if (tier != MaterialTier.FACTORY) expected.add(Armory.id(path + "metal_" + tier.getSerializedName() + (gui ? suffix : "")));
        if (!sprites.equals(expected)) throw new AssertionError(context + " expected " + expected + ", got " + sprites);
    }

    static void arrange(Minecraft client) {
        fov = client.options.fov().get();
        client.options.fov().set(36);
        client.player.getInventory().setSelectedSlot(8);
        var server = client.getSingleplayerServer();
        var id = client.player.getUUID();
        server.execute(() -> {
            var player = server.getPlayerList().getPlayer(id);
            var level = player.level();
            var origin = player.blockPosition().east(12);
            for (var pos : BlockPos.betweenClosed(origin.offset(-4, -1, -5), origin.offset(3, 3, -5)))
                level.setBlockAndUpdate(pos, Blocks.DYED_TERRACOTTA.cyan().defaultBlockState());
            var blades = List.of(MeleeItems.OFFICER_SWORD.toStack(), sword(Tassel.COMPANY, MaterialTier.FACTORY),
                    sword(Tassel.GENERAL, MaterialTier.FACTORY), sword(Tassel.COMPANY, MaterialTier.DIAMOND),
                    MeleeItems.OFFICER_SWORD.toStack(), sword(Tassel.COMPANY, MaterialTier.GOLD),
                    sword(Tassel.GENERAL, MaterialTier.NETHERITE), sword(Tassel.GENERAL, MaterialTier.STAR));
            player.getInventory().clearContent();
            for (int i = 0; i < blades.size(); i++) {
                var stack = blades.get(i);
                if (i < 4) OfficerSword.toggle(stack);
                player.getInventory().setItem(i, stack);
                var frame = new GlowItemFrame(level, origin.offset(i % 4 - 2, 1 - i / 4, -4), Direction.SOUTH);
                frame.setItem(stack);
                level.addFreshEntity(frame);
            }
            player.teleportTo(level, origin.getX(), origin.getY(), origin.getZ() + .5, Set.of(), 180, 6, true);
        });
    }

    static boolean ready(Minecraft client) {
        if (view == 0) return client.level.getEntitiesOfClass(GlowItemFrame.class, client.player.getBoundingBox().inflate(6)).size() == 8;
        return MaterialTier.of(client.player.getMainHandItem()) == MaterialTier.DIAMOND
                && MaterialTier.of(client.player.getOffhandItem()) == MaterialTier.STAR;
    }

    static String pictureName() { return "officer-sword-" + VIEWS.get(view) + ".png"; }

    static boolean advance(Minecraft client) {
        if (++view == 1) {
            client.player.getInventory().setSelectedSlot(3);
            client.options.fov().set(70);
            var server = client.getSingleplayerServer();
            var id = client.player.getUUID();
            server.execute(() -> server.getPlayerList().getPlayer(id).setItemInHand(InteractionHand.OFF_HAND,
                    sword(Tassel.GENERAL, MaterialTier.STAR)));
        } else if (view == 2) {
            client.options.fov().set(46);
            client.options.setCameraType(CameraType.THIRD_PERSON_FRONT);
        } else {
            client.options.fov().set(fov);
            client.options.setCameraType(CameraType.FIRST_PERSON);
            return false;
        }
        return true;
    }
}
