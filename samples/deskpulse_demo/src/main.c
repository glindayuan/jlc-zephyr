/*
 * SPDX-License-Identifier: Apache-2.0
 *
 * jlc-zephyr DeskPulse Demo Firmware (Hardware-Agnostic Zephyr Application)
 *
 * All pin assignments come strictly from the JLCEDA-generated DeviceTree:
 *   - led0          : Status Red LED (LED2)
 *   - ambient-temp0 : SHT30-DIS I2C Temp/Humidity Sensor (0x44)
 *   - spi-flash0    : W25Q64JV 8MB External SPI NOR Flash
 *   - qdec0         : EC11 Rotary Encoder (gpio-qdec)
 *   - sw0/sw1/sw2   : BOOT / USER / EC11 push buttons (gpio-keys)
 *   - buzzer        : MLT-8530 Passive Buzzer (PWM)
 *   - zephyr,user   : ALS-PT19 Ambient Light ADC channel
 *   - lcd_power_reg : AO3401A P-MOS + ME6211 1.8V Display Rail Switch
 */

#include <zephyr/kernel.h>
#include <zephyr/device.h>
#include <zephyr/devicetree.h>
#include <zephyr/drivers/adc.h>
#include <zephyr/drivers/flash.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/pwm.h>
#include <zephyr/drivers/regulator.h>
#include <zephyr/drivers/sensor.h>
#include <zephyr/input/input.h>
#include <zephyr/logging/log.h>

LOG_MODULE_REGISTER(deskpulse, LOG_LEVEL_INF);

static const struct gpio_dt_spec status_led = GPIO_DT_SPEC_GET(DT_ALIAS(led0), gpios);
static const struct pwm_dt_spec buzzer = PWM_DT_SPEC_GET(DT_NODELABEL(buzzer));
static const struct adc_dt_spec light_adc = ADC_DT_SPEC_GET_BY_IDX(DT_PATH(zephyr_user), 0);
static const struct device *const sht30_dev = DEVICE_DT_GET(DT_ALIAS(ambient_temp0));
static const struct device *const flash_dev = DEVICE_DT_GET(DT_ALIAS(spi_flash0));
static const struct device *const lcd_pwr = DEVICE_DT_GET(DT_NODELABEL(lcd_power_reg));

static void buzzer_beep(uint32_t freq_hz, uint32_t duration_ms)
{
	if (!pwm_is_ready_dt(&buzzer)) {
		return;
	}
	uint32_t period_ns = 1000000000U / freq_hz;
	pwm_set_dt(&buzzer, period_ns, period_ns / 2U);
	k_msleep(duration_ms);
	pwm_set_dt(&buzzer, period_ns, 0U);
}

static void on_input_event(struct input_event *evt, void *user_data)
{
	ARG_UNUSED(user_data);
	if (evt->type == INPUT_EV_REL && evt->code == INPUT_REL_WHEEL) {
		LOG_INF("EC11 Rotary Delta: %d", evt->value);
		buzzer_beep(evt->value > 0 ? 3200 : 2200, 15);
	} else if (evt->type == INPUT_EV_KEY && evt->value == 1) {
		LOG_INF("Key Pressed: code=%u", evt->code);
		buzzer_beep(2700, 25);
	}
}

INPUT_CALLBACK_DEFINE(NULL, on_input_event, NULL);

int main(void)
{
	LOG_INF("=== jlc-zephyr DeskPulse Portable Firmware Boot ===");

	if (gpio_is_ready_dt(&status_led)) {
		gpio_pin_configure_dt(&status_led, GPIO_OUTPUT_ACTIVE);
	}

	if (device_is_ready(lcd_pwr)) {
		regulator_enable(lcd_pwr);
		LOG_INF("Display dual-rail power (LCD_3V3 + LCD_1V8) enabled");
	}

	if (device_is_ready(flash_dev)) {
		uint64_t flash_size = 0;
		flash_get_size(flash_dev, &flash_size);
		LOG_INF("External SPI Flash ready: %llu bytes (W25Q64)", flash_size);
	} else {
		LOG_WRN("External SPI Flash not ready");
	}

	if (adc_is_ready_dt(&light_adc)) {
		adc_channel_setup_dt(&light_adc);
	}

	buzzer_beep(2700, 60);

	int16_t adc_raw = 0;
	struct adc_sequence seq = {
		.buffer = &adc_raw,
		.buffer_size = sizeof(adc_raw),
	};
	adc_sequence_init_dt(&light_adc, &seq);

	while (1) {
		gpio_pin_toggle_dt(&status_led);

		if (device_is_ready(sht30_dev) && sensor_sample_fetch(sht30_dev) == 0) {
			struct sensor_value temp, hum;
			sensor_channel_get(sht30_dev, SENSOR_CHAN_AMBIENT_TEMP, &temp);
			sensor_channel_get(sht30_dev, SENSOR_CHAN_HUMIDITY, &hum);
			LOG_INF("SHT30: %.2f C, %.2f %%RH",
				sensor_value_to_double(&temp),
				sensor_value_to_double(&hum));
		}

		if (adc_is_ready_dt(&light_adc) && adc_read_dt(&light_adc, &seq) == 0) {
			int32_t mv = adc_raw;
			adc_raw_to_millivolts_dt(&light_adc, &mv);
			LOG_INF("ALS-PT19 Ambient Light: raw=%d (%d mV)", adc_raw, mv);
		}

		k_msleep(2000);
	}
	return 0;
}
