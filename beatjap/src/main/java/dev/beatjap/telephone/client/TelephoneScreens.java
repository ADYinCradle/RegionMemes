package dev.beatjap.telephone.client;

import com.mojang.blaze3d.platform.InputConstants;
import dev.beatjap.Beatjap;
import dev.beatjap.telephone.TelephoneNetwork;
import dev.beatjap.telephone.TelephonePackets;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.components.ObjectSelectionList;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.network.chat.CommonComponents;
import net.minecraft.network.chat.Component;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;
import net.neoforged.neoforge.client.network.event.RegisterClientPayloadHandlersEvent;

@EventBusSubscriber(modid = Beatjap.MOD_ID, value = Dist.CLIENT)
public final class TelephoneScreens {
    private TelephoneScreens() {}

    @SubscribeEvent
    public static void register(RegisterClientPayloadHandlersEvent event) {
        event.register(TelephonePackets.OpenList.TYPE,
                (packet, context) -> Minecraft.getInstance().gui.setScreen(new DestinationsScreen(packet)));
        event.register(TelephonePackets.OpenName.TYPE,
                (packet, context) -> Minecraft.getInstance().gui.setScreen(new NameScreen(packet)));
    }

    private static Component label(String key, Object... args) {
        return Component.translatable("telephone.beatjap." + key, args);
    }

    private static final class NameScreen extends Screen {
        private final TelephonePackets.OpenName request;
        private String draft;
        private Button confirm;

        NameScreen(TelephonePackets.OpenName request) {
            super(label(request.name().isEmpty() ? "name_title" : "rename_title"));
            this.request = request;
            this.draft = request.name();
        }

        @Override
        protected void init() {
            int middle = height / 2;
            int boxWidth = Math.min(220, width - 20);
            var name = addRenderableWidget(new EditBox(font, (width - boxWidth) / 2, middle - 15, boxWidth, 20,
                    label("name_hint")));
            name.setMaxLength(TelephoneNetwork.MAX_NAME_LENGTH);
            name.setHint(label("name_hint"));
            name.setValue(draft);
            confirm = addRenderableWidget(Button.builder(CommonComponents.GUI_DONE, button -> submit())
                    .bounds(width / 2 - 104, middle + 14, 100, 20).build());
            confirm.active = !draft.isBlank();
            name.setResponder(value -> {
                draft = value;
                confirm.active = !value.isBlank();
            });
            addRenderableWidget(Button.builder(CommonComponents.GUI_CANCEL, button -> onClose())
                    .bounds(width / 2 + 4, middle + 14, 100, 20).build());
            setInitialFocus(name);
        }

        @Override
        public boolean keyPressed(KeyEvent event) {
            if (super.keyPressed(event)) {
                return true;
            }
            if (confirm.active && (event.key() == InputConstants.KEY_RETURN || event.key() == InputConstants.KEY_NUMPADENTER)) {
                submit();
                return true;
            }
            return false;
        }

        private void submit() {
            ClientPacketDistributor.sendToServer(new TelephonePackets.SubmitName(request.source(), draft));
            onClose();
        }

        @Override
        public void extractRenderState(GuiGraphicsExtractor graphics, int mouseX, int mouseY, float partialTick) {
            super.extractRenderState(graphics, mouseX, mouseY, partialTick);
            graphics.centeredText(font, title, width / 2, height / 2 - 36, 0xFFFFFFFF);
        }

        @Override public boolean isPauseScreen() { return false; }
    }

    private static final class DestinationsScreen extends Screen {
        private final TelephonePackets.OpenList request;
        private DestinationList destinations;

        DestinationsScreen(TelephonePackets.OpenList request) {
            super(label("list_title"));
            this.request = request;
        }

        @Override
        protected void init() {
            var travel = addRenderableWidget(Button.builder(label("travel"), button -> {
                var target = destinations.getSelected();
                if (target != null) {
                    ClientPacketDistributor.sendToServer(new TelephonePackets.SelectTarget(request.source(), target.destination.address()));
                    onClose();
                }
            }).bounds(width / 2 - 104, height - 27, 100, 20).build());
            travel.active = false;
            addRenderableWidget(Button.builder(CommonComponents.GUI_CANCEL, button -> onClose())
                    .bounds(width / 2 + 4, height - 27, 100, 20).build());
            destinations = addRenderableWidget(new DestinationList(travel));
        }

        @Override
        public void extractRenderState(GuiGraphicsExtractor graphics, int mouseX, int mouseY, float partialTick) {
            super.extractRenderState(graphics, mouseX, mouseY, partialTick);
            graphics.centeredText(font, title, width / 2, 10, 0xFFFFFFFF);
            graphics.centeredText(font, font.plainSubstrByWidth(request.record().getString(), width - 16),
                    width / 2, 23, 0xFFB0B0B0);
            if (request.destinations().isEmpty()) {
                graphics.centeredText(font, label("empty"), width / 2, height / 2, 0xFFB0B0B0);
            }
        }

        @Override public boolean isPauseScreen() { return false; }

        private final class DestinationList extends ObjectSelectionList<DestinationRow> {
            private final Button travel;

            DestinationList(Button travel) {
                super(DestinationsScreen.this.minecraft, DestinationsScreen.this.width, DestinationsScreen.this.height - 73, 39, 28);
                this.travel = travel;
                for (var destination : request.destinations()) {
                    addEntry(new DestinationRow(destination));
                }
            }

            @Override
            public void setSelected(DestinationRow row) {
                super.setSelected(row);
                travel.active = row != null;
            }

            @Override
            public int getRowWidth() {
                return Math.min(440, DestinationsScreen.this.width - 26);
            }
        }

        private final class DestinationRow extends ObjectSelectionList.Entry<DestinationRow> {
            private final TelephonePackets.Destination destination;
            private final Component details;

            DestinationRow(TelephonePackets.Destination destination) {
                this.destination = destination;
                var address = destination.address();
                String distanceKey = address.dimension().equals(request.source().dimension()) ? "distance" : "scaled_distance";
                details = label("details", address.dimension().identifier().toString(), label(distanceKey, destination.distance()));
            }

            @Override
            public Component getNarration() {
                return Component.literal(destination.name()).append(". ").append(details);
            }

            @Override
            public void extractContent(GuiGraphicsExtractor graphics, int mouseX, int mouseY, boolean hovered, float partialTick) {
                int x = getContentX() + 5;
                int y = getContentY() + 4;
                int textWidth = getContentWidth() - 10;
                graphics.text(font, font.plainSubstrByWidth(destination.name(), textWidth), x, y, 0xFFFFFFFF);
                graphics.text(font, font.plainSubstrByWidth(details.getString(), textWidth), x, y + 11, 0xFFB0B0B0);
            }
        }
    }
}
