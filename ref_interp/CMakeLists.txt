option(LIRA_REF_INTERP "Include the LIRA reference interpreter" ON)

if(LIRA_REF_INTERP)
  set(LIRA_REF_INTERP_DIR "${PROJECT_SOURCE_DIR}" CACHE PATH "LIRA source directory")
  add_custom_target(ref_interp ALL
    COMMAND ${CMAKE_COMMAND}
      -DINPUT=${CMAKE_CURRENT_LIST_DIR}/ref_interp.in
      -DOUTPUT=${CMAKE_CURRENT_BINARY_DIR}/ref_interp
      -DLIRA_REF_INTERP_DIR=${LIRA_REF_INTERP_DIR}
      -P ${PROJECT_SOURCE_DIR}/cmake/configure_ref_interp.cmake
    DEPENDS ${CMAKE_CURRENT_LIST_DIR}/ref_interp.in
    COMMENT "Generating the reference interpreter launcher script"
    VERBATIM
  )
  install(PROGRAMS ${CMAKE_CURRENT_BINARY_DIR}/ref_interp DESTINATION bin)
endif()
