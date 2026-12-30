/*
	SlimeVR Code is placed under the MIT license
	Copyright (c) 2022 TheDevMinerTV

	Permission is hereby granted, free of charge, to any person obtaining a copy
	of this software and associated documentation files (the "Software"), to deal
	in the Software without restriction, including without limitation the rights
	to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
	copies of the Software, and to permit persons to whom the Software is
	furnished to do so, subject to the following conditions:

	The above copyright notice and this permission notice shall be included in
	all copies or substantial portions of the Software.

	THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
	IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
	FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
	AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
	LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
	OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
	THE SOFTWARE.
*/

#include "SensorManager.h"

#include <array>

#include "../debugging/Benchmark.h"
#include "SensorBuilder.h"

#ifdef ESP32
#include <esp_heap_caps.h>
#include <sdkconfig.h>
#ifdef CONFIG_SPIRAM
#include <esp_psram.h>
#endif
#endif

namespace SlimeVR::Sensors {

std::array<SlimeVR::Debugging::Benchmark, 2> sensorLoopBMs{
	SlimeVR::Debugging::Benchmark{"IMU1 Sensor loop"},
	SlimeVR::Debugging::Benchmark{"IMU2 Sensor loop"}
};
SlimeVR::Debugging::Benchmark sensorManagerNetworkingBM{"sensorManager Network"};

void SensorManager::setup() {
	if (m_MCP.begin_I2C()) {
		m_Logger.info("MCP initialized");
	}

#if defined(ESP32) && defined(CONFIG_SPIRAM) && MAX_SENSORS_COUNT > 16
	// Each sensor is ~2 KB in allocations under ESP-IDF's 4 KB "always internal"
	// threshold (CONFIG_SPIRAM_MALLOC_ALWAYSINTERNAL), so a long sensor list fills
	// internal RAM and Wi-Fi then can't start. With PSRAM, build the sensors there
	// instead. Boards with 16 sensors or fewer are unaffected.
	const bool sensorsInPsram = esp_psram_get_size() > 0;
	if (sensorsInPsram) {
		heap_caps_malloc_extmem_enable(0);
	}
#endif

	SensorBuilder sensorBuilder = SensorBuilder(this);
	uint8_t activeSensorCount = sensorBuilder.buildAllSensors();

#if defined(ESP32) && defined(CONFIG_SPIRAM) && MAX_SENSORS_COUNT > 16
	if (sensorsInPsram) {
		heap_caps_malloc_extmem_enable(CONFIG_SPIRAM_MALLOC_ALWAYSINTERNAL);
	}
#endif

	m_Logger.info("%d sensor(s) configured", activeSensorCount);
#ifdef ESP32
	m_Logger.debug(
		"Free heap after sensors: %u internal (largest block %u), %u PSRAM",
		static_cast<unsigned>(heap_caps_get_free_size(MALLOC_CAP_INTERNAL)),
		static_cast<unsigned>(heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL)),
		static_cast<unsigned>(heap_caps_get_free_size(MALLOC_CAP_SPIRAM))
	);
#endif
	// Check and scan i2c if no sensors active
	if (activeSensorCount == 0) {
		m_Logger.error(
			"Can't find I2C device on provided addresses, scanning for all I2C devices "
			"in the background"
		);
		I2CSCAN::scani2cports();
	}
}

void SensorManager::postSetup() {
	for (auto& sensor : m_Sensors) {
		if (sensor->isWorking()) {
			if (sensor->m_hwInterface != nullptr) {
				sensor->m_hwInterface->swapIn();
			}
			sensor->postSetup();
		}
	}
}

void SensorManager::update() {
	// Gather IMU data
	bool allIMUGood = true;
	size_t sensorId = 0;
	for (auto& sensor : m_Sensors) {
		if (sensorId < sensorLoopBMs.size()) {
			sensorLoopBMs[sensorId].before();
		}

		if (sensor->isWorking()) {
			if (sensor->m_hwInterface != nullptr) {
				sensor->m_hwInterface->swapIn();
			}
			sensor->motionLoop();
		}
		if (sensor->getSensorState() == SensorStatus::SENSOR_ERROR) {
			allIMUGood = false;
		}

		if (sensorId < sensorLoopBMs.size()) {
			sensorLoopBMs[sensorId].after();
		}
		sensorId++;
	}

	statusManager.setStatus(SlimeVR::Status::IMU_ERROR, !allIMUGood);

	if (!networkConnection.isConnected()) {
		return;
	}

	// The last send failed (out of buffers): the data waits rather than fail again
	if (networkConnection.isSendingPaused()) {
		return;
	}

#ifndef PACKET_BUNDLING
	static_assert(false, "PACKET_BUNDLING not set");
#endif
#if PACKET_BUNDLING == PACKET_BUNDLING_BUFFERED
	uint32_t now = micros();
	bool shouldSend = false;
	bool allSensorsReady = true;
	for (auto& sensor : m_Sensors) {
		if (!sensor->isWorking()) {
			continue;
		}
		if (sensor->hasNewDataToSend()) {
			shouldSend = true;
		}
		allSensorsReady &= sensor->hasNewDataToSend();
	}

	if (now - m_LastBundleSentAtMicros < PACKET_BUNDLING_BUFFER_SIZE_MICROS) {
		shouldSend &= allSensorsReady;
	}

	if (!shouldSend) {
		return;
	}

	m_LastBundleSentAtMicros = now;
#endif

	sensorManagerNetworkingBM.before();
#if PACKET_BUNDLING != PACKET_BUNDLING_DISABLED
	networkConnection.beginBundle();
#endif

	for (auto& sensor : m_Sensors) {
		if (sensor->isWorking()) {
			sensor->sendData();
		}
	}

#if PACKET_BUNDLING != PACKET_BUNDLING_DISABLED
	networkConnection.endBundle();
#endif
	sensorManagerNetworkingBM.after();
}

}  // namespace SlimeVR::Sensors
